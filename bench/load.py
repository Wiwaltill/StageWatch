"""Exercise a separate StageWatch process on loopback with isolated demo data."""

import argparse
import asyncio
import contextlib
import json
import math
import multiprocessing
import os
import secrets
import socket
import sqlite3
import tempfile
import time
from collections import Counter, deque
from pathlib import Path
from statistics import mean

import httpx
import psutil
import uvicorn
from websockets.asyncio.client import connect


def seed(path, count):
    from backend.main import initialize
    from backend.inventory import Device

    # Refuse to overwrite any existing database, even if passed by mistake.
    path.touch(mode=0o600, exist_ok=False)
    with contextlib.closing(sqlite3.connect(path)) as db:
        initialize(db)
        with db:
            pid = db.execute("SELECT id FROM productions WHERE demo=1").fetchone()[0]
            db.execute("DELETE FROM devices")
            db.execute(
                "UPDATE productions SET name='Simulation Lasttest' WHERE id=?", (pid,)
            )
            db.execute("UPDATE operations SET active='3' WHERE pid=?", (pid,))
            db.executemany(
                "INSERT INTO devices(config) VALUES(?)",
                (
                    (
                        Device(
                            name=f"Demo {index:04}",
                            trade=("Audio", "Video", "Licht", "Netzwerk")[index % 4],
                            checks=["Demo"],
                            production=pid,
                        ).model_dump_json(),
                    )
                    for index in range(count)
                ),
            )


def server(listener, path, counters):
    os.environ["STAGEWATCH_DB"] = str(path)
    from backend import adapters, main

    attempts = Counter()

    async def simulated(device):
        counters[0] += 1
        counters[1] = max(counters[0], counters[1])
        try:
            counters[2] += 1
            key = device["id"]
            attempts[key] += 1
            if key % 10 == 0 and attempts[key] % 3 == 2:
                counters[3] += 1
                await asyncio.sleep(0.035)
                return adapters.Reading("error")
            await asyncio.sleep(0.002)
            return adapters.Reading("ok", "ok", "ok")
        finally:
            counters[0] -= 1

    # Replace only the demo transport in the dedicated child. Keep the actual
    # scheduler, timeouts, SQLite writes, alarm engine and websocket sender.
    adapters.ADAPTERS["Demo"] = simulated
    engine = uvicorn.Server(
        uvicorn.Config(
            main.app,
            access_log=False,
            proxy_headers=False,
            log_level="warning",
            timeout_graceful_shutdown=5,
        )
    )
    engine.run(sockets=[listener])


def p95(values):
    return (
        round(sorted(values)[math.ceil(len(values) * 0.95) - 1], 2) if values else None
    )


class Stream:
    def __init__(self):
        self.frames = self.bytes = self.snapshots = self.max_devices = self.errors = 0
        self.last = self.max_gap = 0.0
        self.last_snapshot = 0.0
        self.lags = deque(maxlen=50_000)
        self.reconnecting = 0.0
        self.recovery = None

    def frame(self, payload):
        now = time.monotonic()
        if self.last:
            self.max_gap = max(self.max_gap, now - self.last)
        self.last = now
        self.frames += 1
        self.bytes += len(payload.encode() if isinstance(payload, str) else payload)
        record = json.loads(payload)
        if "devices" in record:
            self.snapshots += 1
            self.last_snapshot = now
            self.max_devices = max(self.max_devices, len(record["devices"]))
            if self.reconnecting:
                self.recovery = round(1000 * (now - self.reconnecting), 2)
                self.reconnecting = 0
        if record.get("now"):
            self.lags.append(1000 * (time.time() - record["now"]))

    def observe(self, ws):
        ws.on("framereceived", self.frame)

    def js_error(self, _):
        self.errors += 1


async def raw_stream(url, cookie, observer, reload_event):
    while True:
        async with connect(
            url.replace("http://", "ws://") + "/ws?v=3",
            origin=url,
            proxy=None,
            additional_headers={"Cookie": "sw_session=" + cookie},
            max_size=32 * 1024 * 1024,
        ) as ws:
            while not reload_event.is_set():
                observer.frame(await asyncio.wait_for(ws.recv(), timeout=12))
            observer.reconnecting = time.monotonic()
            reload_event.clear()


async def setup(http, child):
    credentials = {"name": "demo", "password": secrets.token_urlsafe(24)}
    for _ in range(150):
        if not child.is_alive():
            raise RuntimeError("Server vor Initialisierung beendet")
        try:
            result = await http.get("/api/session")
            result.raise_for_status()
            if result.json().get("setup"):
                response = await http.post("/api/setup", json=credentials)
                response.raise_for_status()
                return credentials
            raise RuntimeError("Keine leere Testdatenbank")
        except httpx.ConnectError:
            await asyncio.sleep(0.1)
    raise RuntimeError("Kein Testserver erreichbar")


async def monitor(count, args, browser, http, path, child, counters):
    proc = psutil.Process(child.pid)
    address = str(http.base_url).rstrip("/")
    credentials = await setup(http, child)
    token = http.cookies["sw_session"]
    streams = [Stream() for _ in range(args.clients)]
    pages, tasks, events = {}, [], []
    rss, cpu, fd, http_ms, ui_ms = (deque(maxlen=50_000) for _ in range(5))
    proc.cpu_percent()
    old_size = path.stat().st_size
    async with contextlib.AsyncExitStack() as stack:

        async def launch_client(ob):
            if browser:
                context = await browser.new_context(
                    viewport={"width": 1440, "height": 960}
                )
                stack.push_async_callback(context.close)
                await context.add_cookies(
                    [dict(name="sw_session", value=token, url=address, httpOnly=True)]
                )
                page = await context.new_page()
                page.on("websocket", ob.observe)
                page.on("pageerror", ob.js_error)
                pages[ob] = page
                await page.goto(address)
            else:
                event = asyncio.Event()
                events.append(event)
                tasks.append(asyncio.create_task(raw_stream(address, token, ob, event)))

        try:
            await asyncio.gather(*(launch_client(s) for s in streams))
            for _ in range(100):
                if all(s.max_devices == count for s in streams):
                    break
                await asyncio.sleep(0.15)
            else:
                raise RuntimeError(
                    f"Unvollständige Erstansicht: {[s.max_devices for s in streams]}"
                )
            started = time.monotonic()
            next_login = started + 10 * 3600
            reloaded = False
            while time.monotonic() - started < args.seconds:
                if not child.is_alive():
                    raise RuntimeError("Server ausgefallen")
                for task in tasks:
                    if task.done():
                        task.result()
                cpu.append(proc.cpu_percent())
                rss.append(proc.memory_info().rss / 1024**2)
                fd.append(proc.num_fds())
                begin = time.monotonic()
                response = await http.get("/api/session")
                response.raise_for_status()
                http_ms.append(1000 * (time.monotonic() - begin))
                if browser:
                    before = time.monotonic()
                    await asyncio.wait_for(
                        asyncio.gather(
                            *(
                                p.evaluate(
                                    "() => new Promise(resolve => requestAnimationFrame(() => resolve(document.body.childElementCount)))"
                                )
                                for p in pages.values()
                            )
                        ),
                        timeout=8,
                    )
                    ui_ms.append(1000 * (time.monotonic() - before))
                if any(time.monotonic() - s.last > 12 for s in streams):
                    raise RuntimeError("WebSocket ohne Aktualisierung >12 s")
                if any(time.monotonic() - s.last_snapshot > 30 for s in streams):
                    raise RuntimeError("WebSocket ohne Gerätedaten >30 s")
                if not reloaded and time.monotonic() - started >= args.seconds / 2:
                    reloaded = True
                    if browser:
                        streams[0].reconnecting = time.monotonic()
                        await pages[streams[0]].reload()
                    else:
                        events[0].set()
                if time.monotonic() >= next_login:
                    # Session lifetime is 12 h. Renew and replace the old connections.
                    (await http.post("/api/login", json=credentials)).raise_for_status()
                    token = http.cookies["sw_session"]
                    if browser:
                        for page in pages.values():
                            await page.context.add_cookies(
                                [
                                    dict(
                                        name="sw_session",
                                        value=token,
                                        url=address,
                                        httpOnly=True,
                                    )
                                ]
                            )
                            await page.reload()
                    else:
                        for task in tasks:
                            task.cancel()
                        await asyncio.gather(*tasks, return_exceptions=True)
                        events.clear()
                        tasks.clear()
                        await asyncio.gather(*(launch_client(s) for s in streams))
                    next_login = time.monotonic() + 10 * 3600
                await asyncio.sleep(
                    max(
                        0,
                        min(
                            1 - (time.monotonic() - begin),
                            args.seconds - (time.monotonic() - started),
                        ),
                    )
                )
            duration = time.monotonic() - started
            result = {
                "devices": count,
                "seconds": round(duration, 2),
                "clients": args.clients,
                "mode": ("Chrome " + browser.version if browser else "WebSocket"),
                "cpu_mean_pct": round(mean(cpu), 2),
                "cpu_peak_pct": round(max(cpu), 2),
                "rss_start_mib": round(rss[0], 2),
                "rss_peak_mib": round(max(rss), 2),
                "rss_end_mib": round(rss[-1], 2),
                "fd_delta": fd[-1] - fd[0],
                "db_delta_kib": round((path.stat().st_size - old_size) / 1024, 2),
                "http_p95_ms": p95(http_ms),
                "animation_frame_p95_ms": p95(ui_ms),
                "ws_frames": sum(s.frames for s in streams),
                "ws_gap_max_s": round(max(s.max_gap for s in streams), 2),
                "ws_age_p95_ms": p95([lag for s in streams for lag in s.lags]),
                "ws_kib_s": round(sum(s.bytes for s in streams) / 1024 / duration, 2),
                "max_parallel_probes": counters[1],
                "probes": counters[2],
                "simulated_errors": counters[3],
                "reconnect_ms": streams[0].recovery,
                "js_errors": sum(s.errors for s in streams),
            }
            if result["js_errors"] or result["reconnect_ms"] is None or not counters[2]:
                raise RuntimeError(f"Lasttest fehlgeschlagen: {result}")
            return result
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)


async def run(count, args, browser):
    ctx = multiprocessing.get_context("spawn")
    with tempfile.TemporaryDirectory() as work, socket.socket() as listener:
        path = Path(work) / "load.sqlite"
        seed(path, count)
        listener.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(listener.getsockname()[1])
        counters = ctx.Array("i", [0] * 4, lock=False)
        child = ctx.Process(target=server, args=(listener, path, counters), daemon=True)
        child.start()
        listener.close()
        try:
            async with httpx.AsyncClient(
                base_url=url, trust_env=False, timeout=10
            ) as http:
                return await monitor(count, args, browser, http, path, child, counters)
        finally:
            child.terminate()
            child.join(15)
            if child.is_alive():
                child.kill()
                child.join()
                raise RuntimeError("Server musste erzwungen beendet werden")


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[50, 100, 250, 500])
    parser.add_argument("--seconds", type=int, default=30, help="Messdauer pro Größe")
    parser.add_argument("--clients", type=int, default=3)
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Reale Chromium-Clients statt reiner WebSockets",
    )
    parser.add_argument("--chrome", help="Pfad zu Chrome statt Playwright-Chromium")
    args = parser.parse_args()
    if not (
        1 <= args.clients <= 24
        and args.seconds >= 8
        and all(1 <= n <= 2000 for n in args.sizes)
    ):
        parser.error("Mindestens 8 Sekunden, 1–24 Clients und 1–2000 Geräte")
    async with contextlib.AsyncExitStack() as stack:
        browser = None
        if args.browser or args.chrome:
            from playwright.async_api import async_playwright

            playwright = await stack.enter_async_context(async_playwright())
            browser = await playwright.chromium.launch(
                headless=True,
                executable_path=args.chrome,
                chromium_sandbox=True,
                args=["--disable-background-networking"],
            )
            stack.push_async_callback(browser.close)
        for count in args.sizes:
            print(json.dumps(await run(count, args, browser)), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
