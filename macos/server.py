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
import ssl
import sys

import psutil
import uvicorn

LOOPBACK = "127.0.0.1"
SUPPORT = Path.home() / "Library/Application Support/StageWatch"
LOG_DIR = Path.home() / "Library/Logs/StageWatch"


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
    from backend import main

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
        while not task.done():
            # Never keep an orphaned server running after the menu process exits.
            if parent and str(os.getppid()) != parent:
                server.should_exit = True
                break
            if server.started and not server.should_exit:
                snapshot = main.health_data(main.app.state.db)
                snapshot["lan"] = len(hosts) > 1 and hosts[
                    -1
                ] in await asyncio.to_thread(local_addresses)
                try:
                    print(json.dumps(snapshot, separators=(",", ":")), flush=True)
                except BrokenPipeError:
                    server.should_exit = True
                    break
            await asyncio.wait([task], timeout=2)
    finally:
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
        hosts, port, tls = configure()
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
    run()
