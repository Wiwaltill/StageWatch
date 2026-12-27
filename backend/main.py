import asyncio
import json
import logging
import os
import sqlite3
import time
from contextlib import asynccontextmanager, suppress
from ipaddress import IPv4Address
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .adapters import ADAPTERS, Reading, check, status

ROOT = Path(__file__).resolve().parents[1]


class Production(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=80)


class Device(Production):
    production: int
    trade: str = Field(min_length=1, max_length=50)
    location: str = Field(min_length=1, max_length=50)
    host: IPv4Address
    port: int = Field(default=443, ge=1, le=65535)
    adapter: str
    dependency: Optional[int] = None
    maintenance: bool = False
    alerts: str = "all"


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
    level = status(d, reading)
    reason = {
        "network": "Netzwerk",
        "communication": "Kommunikation",
        "operation": "Betrieb",
    }
    detail = next((reason[k] for k, v in reading._asdict().items() if v == level), "")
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


async def monitor(state):
    limit = asyncio.Semaphore(32)

    async def probe(d):
        async with limit:
            try:
                reading = await check(d)
            except Exception:
                logging.exception("Adapterfehler für Gerät %s", d["id"])
                reading = Reading()
            if state.revision == revision:
                now = int(time.time())
                with state.db:
                    record(state.db, d, reading, now)
                state.values[d["id"]] = (reading, now)

    while True:
        revision = state.revision
        await asyncio.gather(*(probe(d) for d in devices(state.db)))
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app):
    path = Path(os.getenv("STAGEWATCH_DB", ROOT / "data/stagewatch.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    state = app.state
    state.db = sqlite3.connect(path)
    initialize(state.db)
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


app = FastAPI(lifespan=lifespan)


def allowed(request):
    origin = request.headers.get("origin")
    return not origin or origin == "http://" + request.headers["host"]


@app.middleware("http")
async def same_origin(request: Request, call_next):
    if request.method != "GET" and not allowed(request):
        from fastapi.responses import Response

        return Response(status_code=403)
    return await call_next(request)


def snapshot():
    state = app.state
    db = state.db
    items = devices(db)
    for d in items:
        reading, stamp = state.values.get(d["id"], (Reading(), None))
        d.update(reading._asdict(), status=status(d, reading), checked=stamp)
    return dict(
        productions=rows(db, "SELECT * FROM productions"),
        devices=items,
        incidents=rows(db, "SELECT * FROM incidents ORDER BY id DESC"),
        adapters=list(ADAPTERS),
        now=int(time.time()),
    )


@app.websocket("/ws")
async def stream(ws: WebSocket):
    if not allowed(ws):
        await ws.close()
        return
    await ws.accept()
    try:
        while True:
            await ws.send_json(snapshot())
            await asyncio.sleep(1)
    except (WebSocketDisconnect, OSError):
        pass


def require(condition, message="Eintrag fehlt"):
    if not condition:
        raise HTTPException(400, message)


@app.post("/api/productions")
async def production(p: Production, id: Optional[int] = None):
    db = app.state.db
    try:
        with db:
            if id is None:
                return db.execute(
                    "INSERT INTO productions(name) VALUES(?)", (p.name,)
                ).lastrowid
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


@app.post("/api/devices")
async def save(d: Device, id: Optional[int] = None):
    db = app.state.db
    p = db.execute(
        "SELECT demo FROM productions WHERE id=?", (d.production,)
    ).fetchone()
    require(
        p and d.adapter in ADAPTERS and bool(p[0]) == (d.adapter == "Demo"),
        "Ungültiger Adapter",
    )
    require(d.alerts in ("all", "error", "off"))
    items = {x["id"]: x for x in devices(db) if x["production"] == d.production}
    dep = d.dependency
    while dep is not None:
        require(dep in items and dep != id, "Ungültige oder zyklische Abhängigkeit")
        dep = items[dep]["dependency"]
    with db:
        if id is None:
            id = db.execute(
                "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
            ).lastrowid
        else:
            require(id in items)
            db.execute(
                "UPDATE devices SET config=? WHERE id=?", (d.model_dump_json(), id)
            )
            if any(
                items[id][k] != d.model_dump(mode="json")[k]
                for k in ("maintenance", "host", "port", "adapter")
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
        not any(d["dependency"] == id for d in devices(db)),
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
