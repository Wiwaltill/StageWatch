"""Whitelisted operational evidence. No environment, user strings or device payloads."""

import io
import json
import platform
import time
import zipfile
import sqlite3
from collections import Counter, deque
from fastapi import Response
import psutil
from .inventory import CHECKS


def initialize(state):
    state.started = state.last_tick = state.last_loop = time.monotonic()
    state.last_update = None
    state.clients = 0
    state.logs = deque(maxlen=150)
    state.process = psutil.Process()
    state.process.cpu_percent()
    state.process_cpu = 0
    state.measured = state.started


def report(state, summary):
    now = time.monotonic()
    if now - state.measured >= 1:
        state.process_cpu = state.process.cpu_percent()
        state.measured = now
    database = True
    try:
        db = state.db
        size = (
            db.execute("pragma page_size").fetchone()[0]
            * db.execute("pragma page_count").fetchone()[0]
        )
        if db.execute("PRAGMA user_version").fetchone()[0] <= 0:
            database = False
    except sqlite3.Error:
        database = False
        size = 0
    bad = Counter()
    for readings, _, _ in state.values.values():
        for key, r in readings.items():
            if key in CHECKS and (
                "error" in (r["communication"], r["network"])
                or "Hinweis" in r["metrics"]
            ):
                bad[key] += 1
    alarms = now - state.last_tick
    loop = now - state.last_loop
    jobs = getattr(state, "job_times", {})
    delayed = sum(now - start > 10 for start in jobs.values())
    return dict(
        **summary,
        ok=database
        and alarms < 5
        and loop < 8
        and not (jobs and min(now - t for t in jobs.values()) > 30),
        uptime=int(now - state.started),
        loop=round(loop, 1),
        alarms=round(alarms, 1),
        cpu=state.process_cpu,
        memory=state.process.memory_info().rss,
        clients=state.clients,
        database=database,
        bytes=size,
        failed=bad,
        updated=state.last_update,
        delayed=delayed,
        queue=len(jobs),
        active=getattr(state, "busy", 0),
        backup=bool(state.backup_error)
    )


def install(app, health_data):
    @app.get("/api/diagnostics.zip")
    async def download():
        state = app.state
        db = state.db
        archive = io.BytesIO()
        health = health_data(db)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:

            def add(name, value):
                z.writestr(name, json.dumps(value, ensure_ascii=False, indent=2))

            add(
                "system.json",
                dict(
                    version=app.version,
                    schema=db.execute("pragma user_version").fetchone()[0],
                    utc=int(time.time()),
                    os=platform.system(),
                    kernel=platform.release(),
                    arch=platform.machine(),
                    python=platform.python_version(),
                    health=health,
                ),
            )
            add(
                "configuration.json",
                dict(
                    productions={
                        k: n
                        for k, n in db.execute(
                            "SELECT mode,count(*) FROM productions GROUP BY mode"
                        )
                        if k in ("active", "draft", "paused", "archived")
                    },
                    devices=db.execute("SELECT count(*) FROM devices").fetchone()[0],
                    adapters=Counter(
                        k
                        for (raw,) in db.execute("SELECT config FROM devices")
                        for k in json.loads(raw).get("checks", [])
                        if k in CHECKS
                    ),
                ),
            )
            add(
                "adapters.json",
                [
                    dict(
                        device=i,
                        adapter=k,
                        checked=stamp,
                        success=success,
                        **{
                            dim: v[dim]
                            for dim in (
                                "network",
                                "communication",
                                "operation",
                                "signal",
                            )
                            if v.get(dim) in ("unknown", "ok", "warning", "error")
                        }
                    )
                    for i, (res, stamp, success) in state.values.items()
                    for k, v in res.items()
                    if k in CHECKS
                ],
            )
            add(
                "incidents.json",
                [
                    dict(r)
                    for r in db.execute(
                        "SELECT production,device,level,start,end,ack FROM incidents WHERE level IN ('info','warning','error','critical') ORDER BY id DESC LIMIT 100"
                    )
                ],
            )
            add("monitoring-log.json", list(state.logs))
        return Response(
            archive.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=StageWatch-Diagnose.zip"
            },
        )
