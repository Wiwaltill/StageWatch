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
from .online import dashboard_online
from . import light_agent, snmp_access, switch_links, switches, magewell, surfaces, local_apps, deck_sync, timer_sync, dock_links, video
from .networks import group_for, receiver_ip
from . import phases as ph
from . import qlab_access
from . import (
    autosetup,
    widgets,
    transfer,
    diagnostics,
    backups,
    access,
    schema,
    extensions,
    system_metrics,
    lacp,
    local_addresses,
    light_pair,
)

ROOT = Path(__file__).resolve().parents[1]


def rows(db, query, *params):
    return [dict(row) for row in db.execute(query, params)]


def devices(db):
    return [
        dict({"options": {}, **json.loads(row["config"])}, id=row["id"])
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

    ph.migrate(db)
    schema.migrate4(db)
    with db:
        for row in db.execute("SELECT id,name FROM productions"):
            ph.ensure(db, row["id"], row["name"] == "Karneval 2027")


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
        # Display legacy template labels consistently without rewriting the database.
        if d["kind"] == "Lokale Anwendung":
            d["name"] = local_apps.app_label(d["name"])
        if d["name"] in ("SuperTimeCode Converter", "Art-Net-Timecode · SuperTimeCode Converter"):
            d["name"] = d["name"].replace("SuperTimeCode Converter", "Super Timecode Converter")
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
    links = switch_links.assignments(items)
    for d in items:
        if d["id"] in links:
            d["switch"], d["switch_port"] = links[d["id"]]
            d["portObserved"] = True
    causes(items, configs)


def targets(state):
    ps = {p["id"]: p for p in productions(state.db) if p["mode"] == "active"}
    items = [
        d
        for d in devices(state.db)
        if d["production"] in ps
        and bool(ps[d["production"]]["demo"]) == (d["checks"] == ["Demo"])
    ]
    extensions.reconcile([d for d in items if not ps[d["production"]]["demo"]])
    configs = {k: p["settings"] for k, p in ps.items()}
    return items, configs


def schedule(state, client, items, configs):
    revision = state.revision
    batch = Round(client)
    batch.limit = state.transport
    batch.items = items

    async def probe(d):
        c = configs[d["production"]]
        names = [n for n in d["checks"] if not d["maintenance"] and enabled(n, d, c)]
        results = await asyncio.gather(
            *(asyncio.wait_for(batch.run(n, d, c), 12) for n in names),
            return_exceptions=True,
        )
        for i, r in enumerate(results):
            if not isinstance(r, BaseException):
                try:
                    if (
                        not isinstance(r.get("metrics"), dict)
                        or not isinstance(r["stamp"], int)
                        or not all(
                            r[k] in ("ok", "warning", "error", "unknown")
                            for k in ("network", "communication", "operation", "signal")
                        )
                    ):
                        raise ValueError()
                    json.dumps(r, allow_nan=False, ensure_ascii=False).encode("utf-8")
                except (
                    KeyError,
                    ValueError,
                    TypeError,
                    AttributeError,
                    RecursionError,
                ):
                    r = ValueError("Ungültige Adapterantwort")
            if isinstance(r, BaseException):
                state.logs.append([int(time.time()), names[i], type(r).__name__])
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

    async def work(d):
        key = d["id"]
        try:
            async with state.slots:
                if revision != state.revision:
                    return
                state.busy += 1
                try:
                    value = await probe(d)
                finally:
                    state.busy -= 1
                if revision != state.revision:
                    return
                state.values[key] = value
                failed = any(
                    "error" in (r["communication"], r["network"])
                    or "Hinweis" in r["metrics"]
                    for r in value[0].values()
                )
                retry = (
                    min(3, state.failures_by_device.get(key, 0) + 1)
                    if failed and "Demo" not in d["checks"]
                    else 0
                )
                state.failures_by_device[key] = retry
                # Read only the already running local receivers on each scheduler pass.
                cached_local = (d.get("kind") == "Timecode-Signal" and d["checks"] in (
                    ["MIDI-Timecode"], ["ArtTimeCode"]
                )) or d["checks"] in (["Agent · grandMA3"], ["Agent · DMX-Key"])
                live_atem = not failed and d["checks"] in (["ATEM"], ["ATEM ISO"])
                state.due[key] = time.monotonic() + (0 if cached_local or live_atem else (5, 5, 10, 20)[retry])
                if value[1]:
                    state.last_update = int(time.time())
                state.generation += 1
        except Exception as exc:
            state.logs.append([int(time.time()), "probe", type(exc).__name__])
            state.due[key] = time.monotonic() + 10
            logging.exception("Geräteprüfung abgebrochen")
        finally:
            if state.inflight.get(key) is asyncio.current_task():
                state.inflight.pop(key, None)
                state.job_times.pop(key, None)

    now = time.monotonic()
    for d in items:
        key = d["id"]
        if key not in state.inflight and now >= state.due.get(key, 0):
            state.job_times[key] = now
            state.inflight[key] = asyncio.create_task(work(d))


def start_scheduler(state):
    state.due = {}
    state.inflight = {}
    state.job_times = {}
    state.slots = asyncio.Semaphore(20)
    state.transport = asyncio.Semaphore(8)
    state.failures_by_device = {}
    state.busy = state.generation = 0
    state.frames = {}
    state.logs = getattr(state, "logs", [])


async def poll(state, client):
    """Single bounded sweep, also useful in isolated adapter tests."""
    if not hasattr(state, "inflight"):
        start_scheduler(state)
    items, configs = targets(state)
    state.due.clear()
    schedule(state, client, items, configs)
    await asyncio.gather(*state.inflight.values())
    state.values = {
        d["id"]: state.values[d["id"]] for d in items if d["id"] in state.values
    }
    state.round_id += 1
    with state.db:
        evaluate_alarms(state)


def evaluate_alarms(state):
    items = devices(state.db)
    now = int(time.time())
    annotate(state, items, {p["id"]: p["settings"] for p in productions(state.db)}, now)
    active = {
        row[0]
        for row in state.db.execute("SELECT id FROM productions WHERE mode='active'")
    }
    items = [d for d in items if d["production"] in active]
    switch_links.port_history(state.db, items, record=True)
    ops = ph.enrich(state.db, items, now)
    for d in items:
        o = ops[d["production"]]
        ph.alarm(state.db, d, ph.phase(o), o, now, state.pending)
    return light_agent.wake_targets(items, {
        pid: ph.keep_awake(ph.phase(ops[pid]))
        for (pid,) in state.db.execute("SELECT id FROM productions WHERE demo=0 AND mode='active'")
    })


async def tick(state):
    while True:
        await asyncio.sleep(1)
        try:
            with state.db:
                wake = evaluate_alarms(state)
            light_agent.publish_wake(wake)
            state.last_tick = time.monotonic()
        except Exception:
            state.logs.append([int(time.time()), "alarm"])
            logging.exception("Alarmbewertung fehlgeschlagen")


async def monitor(state):
    async with httpx.AsyncClient(
        trust_env=False, timeout=2, follow_redirects=False
    ) as client:
        previous = -1
        plan = None
        try:
            while True:
                try:
                    if plan is None or plan != state.revision:
                        items, configs = targets(state)
                        plan = state.revision
                    schedule(state, client, items, configs)
                    if state.generation != previous:
                        state.round_id += 1
                        previous = state.generation
                    state.last_loop = time.monotonic()
                except Exception:
                    state.logs.append([int(time.time()), "poll"])
                    logging.exception("Prüfplanung fehlgeschlagen")
                await asyncio.sleep(0.5)
        finally:
            jobs = list(state.inflight.values())
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)


def refresh_setup(state, report):
    updates = [row["id"] for row in report["rows"] if row["changed"]]
    if updates:
        for i in updates:
            state.values.pop(i, None)
            state.pending.pop(i, None)
        changed()


def sync_decks(db, pid, state, origin, rows, *, periodic=False, locations=None):
    pool = deck_sync.validated_surfaces(rows)
    changes, report = autosetup.plan(state, {"Stream Decks": pool}, [], {})
    changes = {i: d for i, d in changes.items() if "Oberfläche" in d.checks}
    if changes:
        autosetup.persist(db, pid, "Companion", state, changes, report)
    relinked = []
    added, removed = deck_sync.reconcile(db, pid, origin, rows, periodic=periodic,
                                         locations=locations, relinked=relinked)
    if changes or added or removed or relinked:
        for i in [*changes, *removed, *relinked]:
            app.state.values.pop(i, None)
            app.state.pending.pop(i, None)
        changed()
    return len(changes) + len(added)


async def timer_display_loop(db):
    while True:
        for (pid,) in db.execute("SELECT id FROM productions WHERE mode='active' AND demo=0").fetchall():
            try:
                state = autosetup.snapshot(db, pid)
                port = state[0]["timer_port"]
                if not port:
                    continue
                rows = await asyncio.wait_for(timer_sync.read(port), 5)
                if state != autosetup.snapshot(db, pid):
                    continue
                added, removed, renamed = timer_sync.reconcile(db, pid, port, rows)
                if added or removed or renamed:
                    for i in removed:
                        app.state.values.pop(i, None)
                        app.state.pending.pop(i, None)
                    changed()
            except (HTTPException, httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError):
                continue
            except Exception:
                logging.error("Display-Abgleich fehlgeschlagen für Produktion %s", pid)
        await asyncio.sleep(15)


async def deck_loop(db):
    while True:
        for (pid,) in db.execute("SELECT id FROM productions WHERE mode='active' AND demo=0").fetchall():
            try:
                state = autosetup.snapshot(db, pid)
                c = state[0]
                origin = f"http://{c['companion']}:{c['companion_port']}"
                token = surfaces.credential(origin)
                if not token:
                    continue
                rows = await surfaces.read_list(origin, token)
                locations = await dock_links.locations(origin, rows)
                if token == surfaces.credential(origin) and state == autosetup.snapshot(db, pid):
                    sync_decks(db, pid, state, origin, rows, periodic=True, locations=locations)
            except HTTPException:
                continue
            except Exception:
                logging.error("Companion-Surface-Abgleich fehlgeschlagen für Produktion %s", pid)
        await asyncio.sleep(30)


async def discovery_loop(state):
    while True:
        try:
            for (pid,) in state.db.execute(
                "SELECT p.id FROM productions p JOIN preferences s ON s.pid=p.id WHERE p.mode='active' AND p.demo=0 AND s.section='networkDiscovery' AND s.value='true'"
            ).fetchall():
                try:
                    report = await autosetup.apply(
                        state.db, pid, "Netzsuche", network_only=True, readings=state.values
                    )
                    refresh_setup(state, report)
                    state.discovery[pid] = dict(
                        stamp=int(time.time()),
                        notes=report["notes"],
                        added=len(report["rows"]),
                    )
                    state.round_id += 1
                except HTTPException as exc:
                    if exc.status_code != 409:
                        raise
        except Exception:
            logging.exception("Automatische Netzsuche fehlgeschlagen")
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    path = Path(os.getenv("STAGEWATCH_DB", ROOT / "data/stagewatch.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    state = app.state
    state.db = sqlite3.connect(path, timeout=0.15)
    if (
        state.db.execute("PRAGMA user_version").fetchone()[0] < schema.VERSION
        and path.exists()
        and path.stat().st_size
    ):
        backup = path.with_name(path.name + ".before-v04-" + str(time.time_ns()))
        schema.backup(state.db, backup)
    initialize(state.db)
    access.initialize(state)
    backups.initialize(state, path)
    diagnostics.initialize(state)
    start_scheduler(state)
    saver = asyncio.create_task(backups.schedule(state))
    state.pending = {}
    state.round_id = 0
    state.subnets = {}
    state.values = {}
    state.revision = 0
    state.address_sample = None
    await local_addresses.refresh(state, changed)
    addresses = asyncio.create_task(local_addresses.monitor(state, changed))
    state.light_enrollment = None
    pairing = asyncio.create_task(light_pair.monitor(state, changed))
    task = asyncio.create_task(monitor(state))
    timer = asyncio.create_task(tick(state))
    host = asyncio.create_task(system_metrics.monitor(state))
    bond = asyncio.create_task(lacp.monitor(state))
    state.discovery = {}
    displays_job = asyncio.create_task(timer_display_loop(state.db))
    decks_job = asyncio.create_task(deck_loop(state.db))
    discovery_job = asyncio.create_task(discovery_loop(state))
    try:
        yield
    finally:
        if state.light_enrollment:
            state.light_enrollment.cancel()
        pairing.cancel()
        with suppress(asyncio.CancelledError):
            await pairing
        addresses.cancel()
        with suppress(asyncio.CancelledError):
            await addresses
        displays_job.cancel()
        with suppress(asyncio.CancelledError):
            await displays_job
        decks_job.cancel()
        with suppress(asyncio.CancelledError):
            await decks_job
        discovery_job.cancel()
        with suppress(asyncio.CancelledError):
            await discovery_job
        saver.cancel()
        with suppress(asyncio.CancelledError):
            await saver
        bond.cancel()
        with suppress(asyncio.CancelledError):
            await bond
        host.cancel()
        with suppress(asyncio.CancelledError):
            await host
        timer.cancel()
        with suppress(asyncio.CancelledError):
            await timer
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        extensions.reconcile([])
        surfaces.tokens.clear()
        magewell.sessions.clear()
        state.db.close()


app = FastAPI(
    lifespan=lifespan,
    title="StageWatch",
    version="1.1.0-rc.1",
    docs_url=None,
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


access.install(app)


def health_data(db):
    try:
        return read_health(db)
    except sqlite3.Error:
        report = diagnostics.report(app.state, dict(incidents=0, show=True))
        report.update(ok=False, database=False)
        return report


def read_health(db):
    count = db.execute("SELECT COUNT(*) FROM incidents WHERE end IS NULL").fetchone()[0]
    show = any(
        ph.phase(dict(active=r[0], plan=json.loads(r[1])))["base"] == 3
        for r in db.execute(
            "SELECT active,plan FROM operations JOIN productions ON pid=id WHERE mode='active'"
        )
    )
    return diagnostics.report(app.state, dict(incidents=count, show=show))


@app.get("/api/health")
async def health():
    return health_data(app.state.db)


def snapshot(include_history=True):
    state = app.state
    db = state.db
    items = devices(db)
    ps = productions(db)
    now = int(time.time())
    annotate(state, items, {p["id"]: p["settings"] for p in ps}, now)
    switch_links.port_history(db, items)
    video.live_routes(items, {p["id"] for p in ps if not p["demo"] and p["mode"] == "active"}, now)
    real = {p["id"]: p["settings"] for p in ps if not p["demo"]}
    for device in items:
        settings = real.get(device["production"])
        if settings is None:
            continue
        device["pendingChecks"] = [
            k for k in device["checks"] if not enabled(k, device, settings)
        ]
        target = device.get("host")
        if "Companion" in device["checks"]:
            target = settings["companion"]
        elif "Show-Timer" in device["checks"]:
            target = "127.0.0.1" if settings["timer_port"] else None
        if target:
            device["automatic_network"] = group_for(target, state.subnets)
    ops = ph.enrich(db, items, now)
    active = {p["id"] for p in ps if p["mode"] == "active"}
    for d in items:
        d["dashboardOnline"] = d["production"] in active and dashboard_online(d, now)
    for p in ps:
        o = ops[p["id"]]
        ph.describe(db, o, [d for d in items if d["production"] == p["id"]], now)
        p["ops"] = o
        p["auto_network"] = autosetup.enabled_discovery(db, p["id"])
        if p["auto_network"] and p["mode"] == "active":
            p["network_run"] = state.discovery.get(p["id"])
    return dict(
        system=getattr(state, "system_summary", {}),
        labels=ph.LABELS,
        scenes=ph.SCENES,
        productions=ps,
        devices=items,
        incidents=(
            rows(
                db,
                "SELECT * FROM incidents WHERE end IS NULL OR (level='critical' AND ack IS NULL) OR id IN (SELECT id FROM incidents WHERE end IS NOT NULL ORDER BY id DESC LIMIT 1000) ORDER BY id DESC",
            )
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
    initial = access.viewer(ws) if access.allowed(ws) else None
    if not initial:
        await ws.close()
        return
    await ws.accept()
    app.state.clients += 1
    v = ws.query_params.get("v")
    previous = None
    try:
        while True:
            if access.viewer(ws) != initial:
                await ws.close(code=4401)
                return
            state = app.state
            now = int(time.time())
            expired = sum(
                not 0 <= now - r["stamp"] <= TTL
                for results, _, _ in state.values.values()
                for r in results.values()
            )
            key = state.round_id, state.db.total_changes, expired
            pulse = {"now": now}
            if v == "3":
                pulse["healthy"] = health_data(state.db)["ok"]
            if key != previous or v not in ("2", "3"):
                unchanged = previous and previous[1] == key[1] and v in ("2", "3")
                tag = (now, key, bool(unchanged), v, pulse.get("healthy"))
                if tag not in state.frames:
                    data = snapshot(not unchanged)
                    if unchanged:
                        data.pop("incidents")
                    if len(state.frames) >= 4:
                        state.frames.clear()
                    state.frames[tag] = json.dumps(
                        {**data, **pulse},
                        ensure_ascii=False,
                        separators=(",", ":"),
                        allow_nan=False,
                    )
                await asyncio.wait_for(ws.send_text(state.frames[tag]), 4)
            else:
                await ws.send_json(pulse)
            previous = key
            await asyncio.sleep(1)
    except sqlite3.Error:
        await ws.close(code=1013)
    except (WebSocketDisconnect, OSError, asyncio.TimeoutError):
        pass
    finally:
        app.state.clients -= 1


def require(condition, message="Eintrag fehlt"):
    if not condition:
        raise HTTPException(400, message)


def changed():
    app.state.revision += 1
    state = app.state
    for task in state.inflight.values():
        task.cancel()
    state.inflight.clear()
    state.due.clear()
    state.failures_by_device.clear()
    state.job_times.clear()
    targets(state)


@app.post("/api/snmp/{pid}/{device_id}")
async def snmp_setup(pid: int, device_id: int, request: Request, body: dict):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403)
    db = app.state.db
    if not db.execute("SELECT 1 FROM productions WHERE id=? AND demo=0", (pid,)).fetchone():
        raise HTTPException(409)
    for d in devices(db):
        if d["id"] == device_id and d["production"] == pid:
            result = snmp_access.configure(d, body)
            if body.get("action") != "status":
                switches.state.cache_clear()
                app.state.values.pop(device_id, None)
                app.state.due.pop(device_id, None)
                task = app.state.inflight.get(device_id)
                if task:
                    task.cancel()
            return result
    raise HTTPException(404)


@app.post("/api/qlab/{pid}/{device_id}")
async def configure_qlab(pid: int, device_id: int, request: Request, body: dict):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403)
    db = app.state.db
    row = db.execute("SELECT mode FROM productions WHERE id=? AND demo=0", (pid,)).fetchone()
    if not row:
        raise HTTPException(409)
    for d in devices(db):
        if d["id"] == device_id and d["production"] == pid:
            result = qlab_access.configure(d, body, row[0] == "active")
            if body.get("action") != "status":
                app.state.values.pop(device_id, None)
                app.state.due.pop(device_id, None)
                task = app.state.inflight.get(device_id)
                if task:
                    task.cancel()
            return result
    raise HTTPException(404)


@app.post("/api/magewell/{pid}/{device_id}")
async def magewell_access(pid: int, device_id: int, request: Request, body: dict):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403)
    db = app.state.db
    if not db.execute("SELECT 1 FROM productions WHERE id=? AND demo=0", (pid,)).fetchone():
        raise HTTPException(409)
    for d in devices(db):
        if d["id"] == device_id and d["production"] == pid:
            result = magewell.configure(d, body)
            if body.get("action") != "status":
                app.state.values.pop(device_id, None)
                app.state.due.pop(device_id, None)
                task = app.state.inflight.get(device_id)
                if task:
                    task.cancel()
            return result
    raise HTTPException(404)


@app.post("/api/surfaces/{pid}")
async def surface_setup(pid: int, request: Request, body: dict):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403)
    db = app.state.db
    state = autosetup.snapshot(db, pid)
    config, items, _ = state
    origin = f"http://{config['companion']}:{config['companion_port']}"
    if not config["companion"] or not config["companion_port"] or body.get("origin") != origin:
        raise HTTPException(409, "Zuerst Companion-Adresse und Port speichern")
    new = body.get("token", "")
    if not isinstance(new, str):
        raise HTTPException(400)
    if body.get("forget") is True:
        surfaces.save_credential(origin, "")
        return dict(added=0, devices=[])
    rows = await surfaces.read_list(origin, new or surfaces.credential(origin))
    locations = await dock_links.locations(origin, rows) if body.get("assign") is True else {}
    user = access.identity(request)
    if not user or user[:2] != (request.state.name, "admin"):
        raise HTTPException(403)
    if autosetup.snapshot(db, pid) != state:
        raise HTTPException(409, "Konfiguration geändert")
    if body.get("assign") is True:
        deck_sync.validated_surfaces(rows)
    if new:
        surfaces.save_credential(origin, new)
    added = sync_decks(db, pid, state, origin, rows, locations=locations) if body.get("assign") is True else 0
    return dict(persistent=surfaces.private_folder() is not None, added=added, devices=[
        dict(id=x["id"], name=x.get("name") or x.get("type") or x["id"],
             connected=x["isConnected"]) for x in rows
    ])


@app.post("/api/signals/{pid}")
async def signal_choices(pid: int, request: Request, art: bool = False):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403)
    autosetup.snapshot(app.state.db, pid)
    if art:
        hits, notes = await autosetup.timecode_setup.discover({"ArtTimeCode"})
        return dict(hits=hits, notes=notes)
    return {"ndi": await autosetup.ndi.browse() or []}


@app.post("/api/auto-setup/{pid}")
async def auto_setup(pid: int, request: Request):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403, "Nur lokal für Administratoren")

    def authorized():
        user = access.identity(request)
        return bool(user and user[:2] == (request.state.name, "admin"))

    report = await autosetup.apply(app.state.db, pid, request.state.name, authorized)
    refresh_setup(app.state, report)
    return report


@app.post("/api/discovery/{pid}")
async def discovery_setting(pid: int, active: bool, request: Request):
    if not access.loopback(request) or request.state.role != "admin":
        raise HTTPException(403, "Nur lokal für Administratoren")
    db = app.state.db
    require(
        db.execute("SELECT 1 FROM productions WHERE id=? AND demo=0", (pid,)).fetchone()
    )
    autosetup.set_discovery(db, pid, request.state.name, active)
    app.state.discovery.pop(pid, None)
    return True


@app.post("/api/mode/{pid}")
async def mode(pid: int, value: str):
    require(value in ("draft", "active", "paused", "archived"))
    db = app.state.db
    with db:
        require(
            db.execute(
                "UPDATE productions SET mode=? WHERE id=? AND demo=0", (value, pid)
            ).rowcount
        )
        if value != "active":
            db.execute(
                "UPDATE incidents SET end=?,closure='Überwachung beendet' WHERE production=? AND end IS NULL",
                (int(time.time()), pid),
            )
        for d in devices(db):
            if d["production"] == pid:
                app.state.values.pop(d["id"], None)
                app.state.pending.pop(d["id"], None)
        changed()


@app.post("/api/layout/{pid}")
async def layout(pid: int, body: dict[str, list[float]]):
    db = app.state.db
    p = next((x for x in productions(db) if x["id"] == pid), None)
    require(p)
    p["settings"]["layout"] = body
    with db:
        db.execute(
            "UPDATE productions SET settings=? WHERE id=?",
            (json.dumps(p["settings"]), pid),
        )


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
                ph.ensure(db, pid, template == "karneval")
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
        changed()


@app.post("/api/settings/{pid}")
async def settings(pid: int, c: Settings):
    db = app.state.db
    items = [x for x in devices(db) if x["production"] == pid]
    c.layout = next(
        (x["settings"]["layout"] for x in productions(db) if x["id"] == pid), {}
    )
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
        changed()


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
    if not p["demo"] and d.options.get("lightAgent") == "1" and not d.options.get("listen_ip"):
        old = items.get(id)
        previous = (old["options"].get("listen_ip") if old and old["host"] == str(d.host)
                    and old["options"].get("lightAgent") == "1" else None)
        local = receiver_ip(d.host, previous) or previous
        require(local, "Kein eindeutiges Lichtnetz. IPv4 des Licht-Macs prüfen oder unter "
                       "„Meldungen, Wartung und weitere Optionen“ die Empfangsadresse festlegen.")
        d.options["listen_ip"] = local
    if id is not None and items[id]["options"].get("discoveryMac") and not d.options.get("discoveryMac"):
        d.options["learnMac"] = "0"
    if "ArtTimeCode" in d.checks and d.host:
        broadcasts = autosetup.timecode_setup.broadcast_addresses(app.state.subnets)
        require(
            str(d.host) not in broadcasts and str(d.host) != "255.255.255.255",
            "Als Sender die IP des Converters eintragen. Broadcast gehört ins Empfangsfeld.",
        )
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
        if not p["demo"]:
            for child_id in light_agent.linked_devices(db, id, d, items):
                invalidate(db, child_id)
        changed()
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
    blockers = []
    for d in devices(db):
        for role, linked in (("Abhängigkeit", id in d["dependencies"]),
                             ("Switch", id == d["switch"]),
                             ("Signalquelle", id == d["source"])):
            if linked:
                blockers.append(f'• {d["name"]} ({role})')
    for production in productions(db):
        for network in production["settings"]["networks"]:
            if network["anchor"] == id:
                blockers.append(f'• {network["name"]} (Netzwerkreferenz)')
    if blockers:
        raise HTTPException(400, "Löschen nicht möglich. Zuerst diese Verknüpfungen entfernen:\n"
                            + "\n".join(blockers))
    with db:
        require(db.execute("DELETE FROM devices WHERE id=?", (id,)).rowcount)
        invalidate(db, id)
        changed()


@app.get("/api/history/{pid}")
async def history(pid: int, before: Optional[int] = None):
    return rows(
        app.state.db,
        "SELECT * FROM incidents WHERE production=? AND end IS NOT NULL AND id<? ORDER BY id DESC LIMIT 100",
        pid,
        before if before is not None else 2**63 - 1,
    )


@app.post("/api/ack-all/{pid}")
async def ack_all(pid: int, body: dict, request: Request):
    ids = body.get("ids", [])
    require(isinstance(ids, list) and all(type(i) is int for i in ids))
    db = app.state.db
    now = int(time.time())
    with db:
        db.executemany(
            "UPDATE incidents SET ack=? WHERE production=? AND id=? AND end IS NULL AND ack IS NULL",
            [(now, pid, i) for i in ids],
        )
        db.execute(
            "INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
            (
                now,
                pid,
                "Sammelquittierung " + json.dumps(ids),
                request.state.name,
            ),
        )
    return True


@app.post("/api/ack/{id}")
async def acknowledge(id: int):
    db = app.state.db
    with db:
        require(
            db.execute(
                "UPDATE incidents SET ack=COALESCE(ack, ?) WHERE id=?",
                (int(time.time()), id),
            ).rowcount
        )


def context(pid):
    db = app.state.db
    prod = next((x for x in productions(db) if x["id"] == pid), None)
    require(prod)
    items = [x for x in devices(db) if x["production"] == pid]
    now = int(time.time())
    annotate(app.state, items, {pid: prod["settings"]}, now)
    o = ph.enrich(db, items, now)[pid]
    return db, prod, o, items, now


@app.post("/api/ops/{pid}")
async def operate(pid: int, body: dict, request: Request):
    if request.state.role != "admin" and body.get("action") not in (
        "start",
        "switch",
        "preview",
        "demand",
    ):
        raise HTTPException(403)
    db, prod, o, items, now = context(pid)
    require(body.get("rev") == o["rev"], "Stand geändert. Bitte neu öffnen.")
    action = body.get("action")
    target = ph.phase(o, body.get("target"))
    require(target, "Zielphase fehlt")
    if action == "preview":
        return [ph.capture(d, target, o, now, False) for d in items]
    with db:
        if action == "plan":
            try:
                plan = ph.Plan.model_validate(body.get("plan"))
            except ValueError:
                raise HTTPException(400, "Phasendaten prüfen")
            require(
                ph.validate_plan(plan, o["active"]),
                "Aktive Phase, Startphase, Prüfpunkte und Regeln prüfen",
            )
            db.execute(
                "UPDATE operations SET plan=? WHERE pid=?",
                (plan.model_dump_json(), pid),
            )
        elif action == "switch":
            require(body.get("confirm") is True and target["id"] != o["active"])
            previous = ph.phase(o)["name"]
            note = []
            for d in items:
                old = d["assessment"]
                new = ph.evaluate(d, target, o["plan"], now, demand=o["demand"])
                if old["state"] not in ("Keine Anforderung", "Erfüllt") and (
                    new["state"] in ("Keine Anforderung", "Erfüllt")
                    or new["level"] == "info"
                ):
                    note.append(d["name"] + " nicht mehr alarmrelevant")
            db.execute(
                "INSERT INTO transitions(pid,stamp,previous,target,note) VALUES(?,?,?,?,?)",
                (pid, now, previous, target["name"], ", ".join(note)),
            )
            db.execute(
                "UPDATE operations SET active=?,since=? WHERE pid=?",
                (target["id"], now, pid),
            )
            db.execute(
                "UPDATE incidents SET end=?,closure=? WHERE production=? AND end IS NULL",
                (now, "Phasenwechsel zu " + target["name"] + " · neu bewertet", pid),
            )
        elif action == "scene":
            require(
                prod["demo"]
                and type(body.get("scene")) is int
                and body.get("scene") in range(len(ph.SCENES))
            )
            db.execute(
                "UPDATE operations SET scene=? WHERE pid=?", (body["scene"], pid)
            )
        elif action == "demand":
            db.execute("UPDATE operations SET demand=1-demand WHERE pid=?", (pid,))
        elif action == "start":
            data = dict(
                production=prod["name"],
                demo=prod["demo"],
                target=target,
                demand=o["demand"],
                issues=rows(
                    db,
                    "SELECT name,level,reason,start,ack FROM incidents WHERE production=? AND end IS NULL",
                    pid,
                ),
                auto=[ph.capture(d, target, o, now) for d in items],
                manual=[
                    dict(t, status="Offen", comment="", stamp=None)
                    for t in o["plan"]["tasks"]
                    if target["id"] in t["targets"]
                ],
            )
            return db.execute(
                "INSERT INTO runs(pid,started,data) VALUES(?,?,?)",
                (pid, now, json.dumps(data)),
            ).lastrowid
        else:
            raise HTTPException(400, "Unbekannte Aktion")
        db.execute("UPDATE operations SET rev=rev+1 WHERE pid=?", (pid,))
        for d in items:
            app.state.pending.pop(d["id"], None)
        evaluate_alarms(app.state)
    return True


def get_run(id):
    row = app.state.db.execute("SELECT * FROM runs WHERE id=?", (id,)).fetchone()
    require(row)
    return dict(dict(row), data=json.loads(row["data"]))


@app.get("/api/runs/{id}")
async def read_run(id: int):
    return get_run(id)


@app.get("/api/runs/{id}/pdf")
async def report(id: int):
    from .reports import pdf
    from fastapi.responses import Response

    run = get_run(id)
    require(run["finished"])
    return Response(
        await asyncio.to_thread(pdf, run),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="StageWatch-{id}.pdf"'},
    )


@app.post("/api/runs/{id}")
async def update_run(id: int, body: dict):
    run = get_run(id)
    require(
        not run["finished"] and body.get("version") == run["version"],
        "Prüflauf geändert. Neu laden.",
    )
    db, prod, o, items, now = context(run["pid"])
    data = run["data"]
    action = body.get("action")
    if action == "manual":
        t = next((t for t in data["manual"] if t["id"] == body.get("task")), None)
        require(
            t
            and body.get("status")
            in [
                "Offen",
                "Bestanden",
                "Fehlgeschlagen",
                "Nicht zutreffend",
                "Übersprungen",
            ]
        )
        comment = str(body.get("comment", "")).strip()
        require(body["status"] != "Übersprungen" or comment, "Begründung fehlt")
        t.update(status=body["status"], comment=comment, stamp=now)
    elif action == "retry":
        for x in data["auto"]:
            if x["assessment"]["state"] in ("Erfüllt", "Keine Anforderung"):
                continue
            d = next((d for d in items if d["id"] == x["id"]), None)
            if d:
                frozen = dict(o, plan={"general": {}}, demand=data.get("demand", 0))
                target = dict(
                    data["target"],
                    rules={"d:" + str(d["id"]): x["assessment"]["rules"]},
                )
                origin = x["assessment"]["origin"]
                x.update(ph.capture(d, target, frozen, now))
                x["assessment"]["origin"] = origin
    elif action == "finish":
        require(
            not any(t["status"] == "Offen" for t in data["manual"]),
            "Manuelle Prüfungen offen",
        )
        run["finished"] = now
    else:
        raise HTTPException(400, "Unbekannte Aktion")
    data["summary"] = ph.summary(data)
    with db:
        db.execute(
            "UPDATE runs SET version=version+1,finished=?,data=? WHERE id=?",
            (run["finished"], json.dumps(data), id),
        )
    return get_run(id)


@app.post("/api/mute/{id}")
async def mute(id: int, minutes: int):
    require(0 <= minutes <= 1440)
    db = app.state.db
    with db:
        require(
            db.execute(
                "UPDATE incidents SET mute=? WHERE id=? AND (end IS NULL OR level='critical')",
                (int(time.time()) + minutes * 60, id),
            ).rowcount
        )


widgets.install(app)
transfer.install(app)
diagnostics.install(app, health_data)
backups.install(app, changed)
system_metrics.install(app)
light_pair.install(app)
extensions.install(app)
app.mount(
    "/", StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False)
)
