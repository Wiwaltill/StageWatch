"""Packaged, single-worker ASGI process, owned by the native menu application."""

import asyncio
import contextlib
import fcntl
import ipaddress
import json
import logging
import logging.handlers
import multiprocessing
import os
from pathlib import Path
import socket
import sqlite3
import ssl
import sys

import psutil
import uvicorn

LOOPBACK = "127.0.0.1"
SUPPORT = Path.home() / "Library/Application Support/StageWatch"
LOG_DIR = Path.home() / "Library/Logs/StageWatch"
log = logging.getLogger("stagewatch.desktop")


def check_database(path):
    """Check an existing store under the server lock, before migration or serving."""
    if not path.exists():
        return
    try:
        # mode=rw permits SQLite's own hot-journal recovery after a crash.
        with contextlib.closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=1)
        ) as db:
            if db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
                raise sqlite3.DatabaseError()
    except sqlite3.Error:
        log.error("SQLite-Schnellprüfung fehlgeschlagen")
        sys.exit(79)
    log.debug("SQLite-Schnellprüfung erfolgreich")


def local_addresses():
    return {
        addr.address
        for group in psutil.net_if_addrs().values()
        for addr in group
        if addr.family == socket.AF_INET
    }


def configure():
    host = os.environ.get("STAGEWATCH_ADDRESS", LOOPBACK)
    try:
        address = ipaddress.IPv4Address(host)
        port = int(os.environ.get("STAGEWATCH_PORT", "8765"))
        if address.is_unspecified or address.is_multicast or not 1024 <= port <= 65535:
            raise ValueError()
    except ValueError:
        sys.exit(72)
    if host == LOOPBACK:
        return [LOOPBACK], port, {}
    cert, key = os.getenv("STAGEWATCH_CERT"), os.getenv("STAGEWATCH_KEY")
    if not cert or not key or address.is_loopback:
        sys.exit(76)
    try:
        ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key, password="")
    except (OSError, ValueError):
        sys.exit(76)
    if host not in local_addresses():
        sys.exit(77)
    return [LOOPBACK, host], port, {"ssl_certfile": cert, "ssl_keyfile": key}


async def serve(hosts, port, tls, sockets):
    from backend import desktop_status, main, remote_view

    remote = remote_view.RemoteView(main.app, Path.cwd(), 8766 if port != 8766 else 8767)

    display = remote_view.RemoteView(main.app, Path.cwd(), 8768 if port != 8768 else 8769,
                                     login_port=remote.port)
    server = uvicorn.Server(
        uvicorn.Config(
            main.app,
            host=hosts[-1],
            port=port,
            proxy_headers=False,
            access_log=False,
            log_config=None,
            timeout_graceful_shutdown=10,
            **tls,
        )
    )
    parent = os.getenv("STAGEWATCH_PARENT")
    task = asyncio.create_task(server.serve(sockets=sockets))
    try:
        check_at = asyncio.get_running_loop().time() + 40
        while not task.done():
            # Never keep an orphaned server running after the menu process exits.
            if parent and str(os.getppid()) != parent:
                server.should_exit = True
                break
            if server.started and not server.should_exit:
                state = main.app.state
                snapshot = main.health_data(state.db)
                try:
                    summary = desktop_status.snapshot(state) if snapshot["ok"] else {}
                except Exception as exc:
                    # A bad display value must not take down monitoring or the iPad.
                    log.error("Menüleistenstatus nicht verfügbar (%s)", type(exc).__name__)
                    snapshot.update(ok=False, show=True)
                    summary = {}
                # Once after warm-up, compare both projections without probing devices.
                if summary and check_at and asyncio.get_running_loop().time() >= check_at:
                    check_at = None
                    try:
                        rows = main.snapshot(include_history=False)["devices"]
                        for prod in summary["productions"]:
                            if prod["demo"] or prod["mode"] != "active":
                                continue
                            group = [d for d in rows if d["production"] == prod["id"]]
                            log.info(
                                "Online-Abgleich ID %d: Menü %d/%d, Dashboard %d/%d",
                                prod["id"], prod["online"], prod["total"],
                                sum(d["dashboardOnline"] for d in group), len(group),
                            )
                    except Exception as exc:
                        log.warning("Online-Abgleich fehlgeschlagen (%s)", type(exc).__name__)
                snapshot.update(productions=[], audible=[])
                snapshot.update(summary)
                screen = await display.update()
                secure = await remote.update()
                snapshot.update(screen or secure)
                if screen.get("remoteURLs") and secure.get("remoteError"):
                    snapshot["loginError"] = secure["remoteError"]
                snapshot["lan"] = len(hosts) > 1 and hosts[
                    -1
                ] in await asyncio.to_thread(local_addresses)
                log.debug(
                    "Status ok=%s LAN=%s Störungen=%s Clients=%s",
                    snapshot["ok"], snapshot["lan"], snapshot["incidents"], snapshot["clients"],
                )
                try:
                    # A busy parent reading the pipe must never block the scheduler.
                    await asyncio.to_thread(
                        print, json.dumps(snapshot, separators=(",", ":")), flush=True
                    )
                except BrokenPipeError:
                    server.should_exit = True
                    break
            await asyncio.wait([task], timeout=2)
    finally:
        await display.close()
        await remote.close()
        server.should_exit = True
        await task
    if not server.started:
        sys.exit(78)


def run():
    os.umask(0o077)
    support = Path(os.getenv("STAGEWATCH_SUPPORT", SUPPORT))
    logs = Path(os.getenv("STAGEWATCH_LOG_DIR", LOG_DIR))
    support.mkdir(exist_ok=True, parents=True)
    logs.mkdir(exist_ok=True, parents=True)
    os.environ["STAGEWATCH_DB"] = str(support / "stagewatch.sqlite")
    os.environ["STAGEWATCH_MTC_HELPER"] = str(
        Path(sys.executable).with_name("StageWatchMTC")
    )
    os.environ["STAGEWATCH_MA_HELPER"] = str(Path(sys.executable).with_name("StageWatchSysmon"))
    os.chdir(support)
    with contextlib.ExitStack() as stack:
        lock = stack.enter_context((support / "server.lock").open("a"))
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit(75)
        logging.basicConfig(
            level=logging.INFO,
            handlers=[
                logging.handlers.RotatingFileHandler(
                    logs / "server.log",
                    maxBytes=1_000_000,
                    backupCount=2,
                    encoding="utf-8",
                )
            ],
            format="%(asctime)s %(levelname)s %(name)s %(message)s",
        )
        # Keep HTTP, WebSocket and third-party debug logging off, even in debug mode.
        if os.getenv("STAGEWATCH_DEBUG") == "1":
            log.setLevel(logging.DEBUG)
        hosts, port, tls = configure()
        check_database(Path(os.environ["STAGEWATCH_DB"]))
        sockets = []
        for host in hosts:
            sock = stack.enter_context(socket.socket())
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, port))
                sock.listen(128)
            except OSError:
                sys.exit(74)
            sockets.append(sock)
        try:
            asyncio.run(serve(hosts, port, tls, sockets))
        except Exception:
            logging.exception("Server abgebrochen")
            raise


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if sys.argv[1:] == ["--snmp-selftest"]:
        from backend.snmp_sha512 import snmp

        engine = snmp.SnmpEngine()
        engine.close_dispatcher()
        print("SNMPv3 engine ready")
    else:
        run()
