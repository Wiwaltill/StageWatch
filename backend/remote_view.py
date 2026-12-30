"""Optional desktop listeners. Shares the running ASGI app and its lifespan."""
import asyncio
import ipaddress
import logging
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import tempfile
import time

import psutil
import uvicorn

log = logging.getLogger("stagewatch.desktop")


def addresses():
    return sorted({
        str(ip) for group in psutil.net_if_addrs().values() for addr in group
        if addr.family in (socket.AF_INET, socket.AF_INET6)
        for ip in [ipaddress.ip_address(addr.address.split("%")[0])]
        if not (ip.is_loopback or ip.is_unspecified or ip.is_multicast
                or (ip.version == 6 and ip.is_link_local))
    }, key=lambda value: (":" in value, value))


def certificate(folder: Path, ips):
    """Keep the signing identity private. Only the DER certificate is shared."""
    folder.mkdir(mode=0o700, exist_ok=True)
    folder.chmod(0o700)
    ca = folder / "StageWatch.cer"
    key = folder / "issuer.key"
    with tempfile.TemporaryDirectory(dir=folder) as directory:
        work = Path(directory)

        def run(*args):
            subprocess.run(["/usr/bin/openssl", *args], cwd=work, check=True,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=15)

        if not ca.exists() and not key.exists():
            (work / "ca.conf").write_text(
                "[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=ca\n"
                "[dn]\nCN=StageWatch " + secrets.token_hex(4) + "\n"
                "[ca]\nbasicConstraints=critical,CA:TRUE,pathlen:0\n"
                "keyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n"
            )
            run("req", "-new", "-x509", "-nodes", "-newkey", "rsa:3072", "-sha256",
                "-days", "3650", "-config", "ca.conf", "-keyout", "issuer.key",
                "-outform", "DER", "-out", "StageWatch.cer")
            (work / "issuer.key").chmod(0o600)
            (work / "issuer.key").replace(key)
            (work / "StageWatch.cer").replace(ca)
        run("x509", "-inform", "DER", "-in", ca, "-out", "issuer.pem")
        run("req", "-new", "-nodes", "-newkey", "rsa:2048", "-keyout", "tls.key",
            "-subj", "/CN=StageWatch", "-out", "tls.csr")
        (work / "ext").write_text(
            "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\nsubjectAltName=" +
            ",".join("IP:" + str(ipaddress.ip_address(ip)) for ip in ips) + "\n"
        )
        run("x509", "-req", "-in", "tls.csr", "-CA", "issuer.pem", "-CAkey", key,
            "-set_serial", "0x01" + secrets.token_hex(15), "-days", "90", "-sha256",
            "-extfile", "ext", "-out", "tls.pem")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(work / "tls.pem", work / "tls.key")
        return context


class RemoteView:
    def __init__(self, app, folder, port, *, login_port=None):
        self.login_port = login_port
        self.app = app
        self.folder = folder
        self.port = port
        self.servers = []
        self.ips = []
        self.renew = 0
        self.retry = 0
        self.worker = None

    async def close(self):
        for server in self.servers:
            server.close()
        # wait_closed() also waits for open WebSockets on Python 3.12.
        # Shut down the protocols first and never stall the local health pulse.
        self.servers.clear()
        if self.worker:
            for connection in list(self.worker.server_state.connections):
                connection.shutdown()
            tasks = list(self.worker.server_state.tasks)
            self.worker = None
            if tasks:
                await asyncio.wait(tasks, timeout=1.2)
        self.ips = []

    def enabled(self):
        flag = self.folder / "remote.enabled"
        try:
            return flag.is_file() and (not self.login_port or flag.read_bytes() == b"display")
        except OSError:
            return False

    async def update(self):
        if not self.enabled():
            await self.close()
            self.retry = 0
            return {}
        failure = ("HTTP-Anzeige nicht verfügbar. Port prüfen." if self.login_port
                   else "HTTPS-Start fehlgeschlagen. Port und Zertifikat prüfen.")
        now = time.monotonic()
        if now < self.retry:
            return {"remoteError": failure}
        try:
            ips = await asyncio.to_thread(addresses)
            if not ips:
                await self.close()
                return {"remoteError": "Keine Netzwerkadresse verfügbar."}
            if self.login_port:
                if not self.servers:
                    await self.start(None)
                self.ips = ips
            elif ips != self.ips or now >= self.renew:
                context = await asyncio.to_thread(certificate, self.folder / "RemoteTLS", ips)
                if not self.enabled():
                    await self.close()
                    return {}
                await self.close()
                await self.start(context)
                self.ips = ips
                self.renew = now + 60 * 86400
            scheme = "http" if self.login_port else "https"
            return {"remoteURLs": [
                f"{scheme}://{'[' + ip + ']' if ':' in ip else ip}:{self.port}" for ip in ips
            ]}
        except Exception:
            log.exception("Fernzugriff konnte nicht gestartet werden")
            await self.close()
            self.retry = now + 30
            return {"remoteError": failure}

    async def start(self, context):
        async def remote(scope, receive, send):
            if self.worker is not worker:
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close"})
                else:
                    await send({"type": "http.response.start", "status": 503, "headers": []})
                    await send({"type": "http.response.body", "body": b""})
                return
            scope["stagewatch.remote"] = True
            if self.login_port:
                scope["stagewatch.display"] = self.login_port
            await self.app(scope, receive, send)

        config = uvicorn.Config(remote, proxy_headers=False, access_log=False,
                                log_config=None, lifespan="off")
        config.load()
        # A separate connection registry allows stopping only the remote clients.
        self.worker = worker = uvicorn.Server(config)

        def protocol():
            return config.http_protocol_class(config=config, server_state=worker.server_state,
                                              app_state={})

        loop = asyncio.get_running_loop()
        for host in (["0.0.0.0", "::"] if socket.has_ipv6 else ["0.0.0.0"]):
            self.servers.append(await loop.create_server(
                protocol, host, self.port, ssl=context, ssl_handshake_timeout=8 if context else None,
            ))
