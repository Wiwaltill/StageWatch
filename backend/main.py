import asyncio
import json
import logging
import os
import sqlite3
import time
from contextlib import asynccontextmanager, suppress
import httpx
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from .inventory import (
    Production,
    Device,
    Settings,
    CHECKS,
    KINDS,
    parents,
    migrate,
    carnival,
)
from .telemetry import sample, TTL, Round, enabled, summarize, causes, VARIABLES

from .adapters import status

ROOT = Path(__file__).resolve().parents[1]


def rows(db, query, *params):
    return [dict(row) for row in db.execute(query, params)]


def devices(db):
    return [
        dict(json.loads(row["config"]), id=row["id"])
        for row in db.execute("SELECT * FROM devices ORDER BY id")
    ]


def initialize(db):
    db.row_factory = sqlite3.Row
    db.executescript(
        """
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS productions(id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT UNIQUE COLLATE NOCASE, demo INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY AUTOINCREMENT, config TEXT);
    CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY AUTOINCREMENT,
      production INTEGER REFERENCES productions(id) ON DELETE CASCADE,
      device INTEGER, name TEXT, level TEXT, reason TEXT, start INTEGER, end INTEGER, ack INTEGER);
    CREATE INDEX IF NOT EXISTS active ON incidents(device,end);
    """
    )
    migrate(db)
    if not db.execute("SELECT 1 FROM productions").fetchone():
        with db:
            pid = db.execute(
                "INSERT INTO productions(name,demo) VALUES('Winter Open Air 2027',1)"
            ).lastrowid
            groups = [
                (
                    "Audio",
                    ["FOH Console", "Stagebox A", "Stagebox B", "System Controller"],
                ),
                ("Licht", ["Lichtpult", "DMX Node 01", "DMX Node 02", "Dimmer Rack"]),
                (
                    "Video",
                    [
                        "Media Server A",
                        "Media Server B",
                        "LED Prozessor",
                        "Videomischer",
                    ],
                ),
                (
                    "Netzwerk",
                    ["Core Switch", "Stage Switch", "Access Point", "Backup Switch"],
                ),
            ]
            for i, (trade, names) in enumerate(groups):
                for j, name in enumerate(names):
                    d = Device(
                        name=name,
                        trade=trade,
                        location=["FOH", "Stage Left", "Stage Right", "Regie"][j],
                        host=f"10.20.{i+1}.{11+j}",
                        adapter="Demo",
                        production=pid,
                        maintenance=i == 3 and j == 3,
                    )
                    db.execute(
                        "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
                    )


def record(db, d, reading, now):
    level = d["status"] if reading is None else status(d, reading)
    reason = {
        "network": "Netzwerk",
        "communication": "Kommunikation",
        "operation": "Betrieb",
        "signal": "Signal",
    }
    detail = next(
        (
            v
            for k, v in reason.items()
            if (d if reading is None else reading._asdict())[k] == level
        ),
        "",
    )
    current = db.execute(
        "SELECT * FROM incidents WHERE device=? AND end IS NULL", (d["id"],)
    ).fetchone()
    if current and current["level"] == level and current["reason"] == detail:
        return
    if current:
        db.execute("UPDATE incidents SET end=? WHERE id=?", (now, current["id"]))
    if level in ("error", "warning"):
        db.execute(
            """INSERT INTO incidents(production,device,name,level,reason,start)
                      VALUES(?,?,?,?,?,?)""",
            (d["production"], d["id"], d["name"], level, detail, now),
        )


def productions(db):
    result = rows(db, "SELECT * FROM productions")
    for p in result:
        p["settings"] = Settings.model_validate_json(p["settings"]).model_dump(
            mode="json"
        )
    return result


def annotate(state, items, configs, now):
    for d in items:
        checks, stamp, success = state.values.get(d["id"], ({}, None, None))
        d.update(
            summarize(d, checks, now), results=checks, checked=stamp, success=success
        )
        if (
            not checks
            and not d["maintenance"]
            and any(enabled(n, d, configs[d["production"]]) for n in d["checks"])
        ):
            d["status"] = "unknown"
    causes(items, configs)


async def poll(state, client):
    revision = state.revision
    items = devices(state.db)
    configs = {p["id"]: p["settings"] for p in productions(state.db)}
    batch = Round(client)

    async def probe(d):
        c = configs[d["production"]]
        names = [n for n in d["checks"] if not d["maintenance"] and enabled(n, d, c)]
        results = await asyncio.gather(
            *(batch.run(n, d, c) for n in names), return_exceptions=True
        )
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                logging.warning(
                    "Prüfung %s fehlgeschlagen: %s", names[i], type(r).__name__
                )
                results[i] = sample(Hinweis="Adapterfehler")
        now = int(time.time())
        previous = state.values.get(d["id"], ({}, None, None))[2]
        good = results and all(
            0 <= now - r["stamp"] <= TTL
            and "ok" in (r["network"], r["communication"])
            and "Hinweis" not in r["metrics"]
            and r["communication"] != "error"
            for r in results
        )
        return (
            dict(zip(names, results)),
            now if results else None,
            min(r["stamp"] for r in results) if good else previous,
        )

    readings = await asyncio.gather(*(probe(d) for d in items))
    if revision != state.revision:
        return
    state.round_id += 1
    state.values = {d["id"]: r for d, r in zip(items, readings)}
    now = int(time.time())
    annotate(state, items, configs, now)
    with state.db:
        for d in items:
            record(state.db, d, None, now)


async def monitor(state):
    async with httpx.AsyncClient(
        trust_env=False, timeout=2, follow_redirects=False
    ) as client:
        while True:
            try:
                await poll(state, client)
            except Exception:
                logging.exception("Prüfrunde fehlgeschlagen")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app):
    path = Path(os.getenv("STAGEWATCH_DB", ROOT / "data/stagewatch.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    state = app.state
    state.db = sqlite3.connect(path)
    if (
        state.db.execute("PRAGMA user_version").fetchone()[0] == 0
        and path.exists()
        and path.stat().st_size
    ):
        backup = path.with_name(path.name + ".before-v02-" + str(time.time_ns()))
        with sqlite3.connect(backup) as copy:
            state.db.backup(copy)
        copy.close()
    initialize(state.db)
    state.round_id = 0
    state.values = {}
    state.revision = 0
    task = asyncio.create_task(monitor(state))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        state.db.close()


app = FastAPI(lifespan=lifespan, title="StageWatch", version="0.2.0")


def allowed(request):
    origin = request.headers.get("origin")
    return not origin or origin == "http://" + request.headers["host"]


@app.middleware("http")
async def same_origin(request: Request, call_next):
    if request.method != "GET" and not allowed(request):
        from fastapi.responses import Response

        return Response(status_code=403)
    return await call_next(request)


def snapshot(include_history=True):
    state = app.state
    db = state.db
    items = devices(db)
    ps = productions(db)
    now = int(time.time())
    annotate(state, items, {p["id"]: p["settings"] for p in ps}, now)
    return dict(
        productions=ps,
        devices=items,
        incidents=(
            rows(db, "SELECT * FROM incidents ORDER BY id DESC")
            if include_history
            else []
        ),
        adapters=CHECKS,
        kinds=KINDS,
        variables=VARIABLES,
        now=now,
    )


@app.websocket("/ws")
async def stream(ws: WebSocket):
    if not allowed(ws):
        await ws.close()
        return
    await ws.accept()
    previous = None
    try:
        while True:
            state = app.state
            now = int(time.time())
            expired = sum(
                not 0 <= now - r["stamp"] <= TTL
                for results, _, _ in state.values.values()
                for r in results.values()
            )
            key = state.round_id, state.db.total_changes, expired
            if key != previous or ws.query_params.get("v") != "2":
                unchanged = (
                    previous
                    and previous[1] == key[1]
                    and ws.query_params.get("v") == "2"
                )
                data = snapshot(not unchanged)
                if unchanged:
                    data.pop("incidents")
                await ws.send_json(data)
            else:
                await ws.send_json({"now": now})
            previous = key
            await asyncio.sleep(1)
    except (WebSocketDisconnect, OSError):
        pass


def require(condition, message="Eintrag fehlt"):
    if not condition:
        raise HTTPException(400, message)


@app.post("/api/productions")
async def production(p: Production, id: Optional[int] = None, template: str = ""):
    db = app.state.db
    try:
        with db:
            if id is None:
                pid = db.execute(
                    "INSERT INTO productions(name) VALUES(?)", (p.name,)
                ).lastrowid
                if template == "karneval":
                    carnival(db, pid)
                return pid
            require(
                db.execute(
                    "UPDATE productions SET name=? WHERE id=?", (p.name, id)
                ).rowcount
            )
            return id
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Produktionsname bereits vergeben")


@app.delete("/api/productions/{id}")
async def remove_production(id: int):
    db = app.state.db
    require(
        not any(d["production"] == id for d in devices(db)), "Zuerst Geräte entfernen"
    )
    require(
        db.execute("SELECT count(*) FROM productions").fetchone()[0] > 1,
        "Letzte Produktion",
    )
    with db:
        require(db.execute("DELETE FROM productions WHERE id=?", (id,)).rowcount)


@app.post("/api/settings/{pid}")
async def settings(pid: int, c: Settings):
    db = app.state.db
    items = [x for x in devices(db) if x["production"] == pid]
    names = {n.name for n in c.networks}
    require(len(names) == len(c.networks), "Doppelter Netzwerkname")
    require(
        all(not x["segment"] or x["segment"] in names for x in items),
        "Netzwerk noch zugeordnet",
    )
    for n in c.networks:
        require(
            n.anchor is None
            or any(x["id"] == n.anchor and "Ping" in x["checks"] for x in items),
            "Referenz benötigt Ping",
        )
    with db:
        require(
            db.execute(
                "UPDATE productions SET settings=? WHERE id=? AND demo=0",
                (c.model_dump_json(), pid),
            ).rowcount
        )
        for x in items:
            app.state.values.pop(x["id"], None)
        app.state.revision += 1


@app.post("/api/devices")
async def save(d: Device, id: Optional[int] = None):
    db = app.state.db
    p = next((x for x in productions(db) if x["id"] == d.production), None)
    require(
        p
        and d.kind in KINDS
        and set(d.checks) <= set(CHECKS)
        and len(d.checks) == len(set(d.checks))
    )
    require(
        d.checks == ["Demo"] if p["demo"] else "Demo" not in d.checks,
        "Ungültiger Adapter",
    )
    items = {x["id"]: x for x in devices(db) if x["production"] == d.production}
    require(id is None or id in items)
    nets = p["settings"]["networks"]
    require(
        not d.segment or any(n["name"] == d.segment for n in nets), "Netzwerk fehlt"
    )
    if id is not None:
        require(items[id]["profile"] == d.profile, "Profil ist festgelegt")
        require(
            "Ping" in d.checks or all(n["anchor"] != id for n in nets),
            "Netzreferenz erfordert Ping",
        )
    if d.profile in ("Sony", "Hisense") or set(d.checks) & {"Sony", "Hisense"}:
        require(
            not d.host and set(d.checks) <= {"Sony", "Hisense", "Modul"},
            "Nur über Companion",
        )
    require(
        d.source is None
        or (d.source in items and items[d.source]["kind"] in KINDS[6:8]),
        "Signalquelle fehlt",
    )
    require(
        not any(x["source"] == id for x in items.values() if id is not None)
        or d.kind in KINDS[6:8],
        "Signalquelle wird verwendet",
    )
    todo = list(parents(d.model_dump()))
    seen = set()
    while todo:
        key = todo.pop()
        require(key in items and key != id, "Ungültige oder zyklische Abhängigkeit")
        if key not in seen:
            seen.add(key)
            todo.extend(parents(items[key]))
    with db:
        if id is None:
            id = db.execute(
                "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
            ).lastrowid
        else:
            db.execute(
                "UPDATE devices SET config=? WHERE id=?", (d.model_dump_json(), id)
            )
            if any(
                items[id][k] != v
                for k, v in d.model_dump(mode="json").items()
                if k
                not in (
                    "name",
                    "alerts",
                    "trade",
                    "location",
                    "dependencies",
                    "switch_port",
                )
            ):
                invalidate(db, id)
        app.state.revision += 1
        return id


def invalidate(db, id):
    app.state.values.pop(id, None)
    db.execute(
        "UPDATE incidents SET end=? WHERE device=? AND end IS NULL",
        (int(time.time()), id),
    )


@app.delete("/api/devices/{id}")
async def remove_device(id: int):
    db = app.state.db
    require(
        not any(id in parents(d) for d in devices(db))
        and not any(
            n["anchor"] == id
            for p in productions(db)
            for n in p["settings"]["networks"]
        ),
        "Gerät hat abhängige Geräte",
    )
    with db:
        require(db.execute("DELETE FROM devices WHERE id=?", (id,)).rowcount)
        invalidate(db, id)
        app.state.revision += 1


@app.post("/api/ack/{id}")
async def acknowledge(id: int):
    db = app.state.db
    with db:
        require(
            db.execute(
                "UPDATE incidents SET ack=? WHERE id=? AND ack IS NULL",
                (int(time.time()), id),
            ).rowcount
        )


app.mount(
    "/", StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False)
)
