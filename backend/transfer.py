"""Versioned, additive production imports. Never restore credentials or live state."""

import asyncio
import json
import math
import re
import sqlite3
import time
from graphlib import TopologicalSorter
from typing import Optional, Literal

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from . import phases, system_metrics
from .inventory import Device, Settings, Production, CHECKS, KINDS, parents

MAX_BYTES = 8 * 1024 * 1024
# Explicitly export only the non-secret options known to this format.
OPTIONS = set(
    """
snmpVersion snmpInterval ifIndices linkRequired snmpPoe portDiscovery autoPort minMinutes expectedVolume
decoderVia ndiName ndiSource ndiSize ndiFps ndiExport ndiTarget qlab_port qlab_workspace
lightAgent listen_ip ma_port art_stream midi_uid tc_group shure_port radio_slot midas_port
midas_channels midas_buses
""".split()
)
SECRET = re.compile(
    r"pass(?:w(?:or|ör)?t|word|phrase)|passwd|pwd|token|secret|community|api[-_ ]?key|private[-_ ]?key|authorization|credential|cookie",
    re.I,
)
CREDENTIAL = re.compile(
    r"-----BEGIN [^-]*PRIVATE KEY-----|\b[a-z]+://[^\s/@]+@|\b(?:Bearer|Basic)\s+\S+|(?:password|passwd|passwort|api[ _-]?key|token|authorization|secret|community|pwd)\s*[:=]\s*\S+|\b(?:ghp_|github_pat_|sk-)[a-zA-Z0-9_-]{16,}",
    re.I,
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class NetworkSettings(Settings):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Item(Device):
    id: PositiveInt


class Event(Strict):
    device: int
    name: str
    level: Literal["info", "warning", "error", "critical"]
    reason: str
    start: int = Field(ge=0, le=253402300799)
    end: int = Field(ge=0, le=253402300799)
    ack: Optional[int] = Field(None, ge=0, le=253402300799)
    closure: Optional[str] = None
    phase: Optional[str] = None


class Bundle(Strict):
    format: Literal["StageWatch.Produktion"]
    version: Literal[1]
    source: PositiveInt
    name: str = Field(min_length=1, max_length=80)
    demo: bool
    settings: NetworkSettings
    devices: list[Item] = Field(max_length=2000)
    plan: phases.Plan
    system: system_metrics.Settings
    dashboard: Optional[dict] = None
    incidents: list[Event] = Field(default_factory=list, max_length=20000)


def require(ok):
    if not ok:
        raise ValueError("Format oder Verweis ungültig")


def unique_keys(items):
    result = {}
    for k, v in items:
        require(k not in result)
        result[k] = v
    return result


def guard_text(value):
    if isinstance(value, str):
        require(
            len(value) <= 16384 and "\0" not in value and not CREDENTIAL.search(value)
        )
        value.encode("utf-8")
    elif isinstance(value, list):
        for v in value:
            guard_text(v)
    elif isinstance(value, dict):
        for k, v in value.items():
            guard_text(k)
            guard_text(v)
    elif type(value) == float:
        require(math.isfinite(value))


def remap_refs(raw, refs, drop=False):
    """Update device-specific settings. On export, prune orphans of deleted items."""

    def key(old):
        require(isinstance(old, str) and re.fullmatch(r"[1-9][0-9]{0,18}", old))
        number = int(old)
        if number not in refs and drop:
            return None
        return str(refs[number])

    settings = raw["settings"]
    positions = {}
    for old, xy in settings.get("layout", {}).items():
        target = key(old)
        if target is not None:
            require(
                len(xy) == 2
                and all(type(n) in (float, int) and abs(n) <= 1_000_000 for n in xy)
            )
            positions[target] = xy
    settings["layout"] = positions
    for network in settings.get("networks", []):
        if network.get("anchor") is not None:
            network["anchor"] = refs[network["anchor"]]

    plan = raw["plan"]
    require(set(plan.get("general", {})) <= {"*"})
    for phase in plan["phases"]:
        rules = {}
        for scope, group in phase.get("rules", {}).items():
            match = re.fullmatch(r"((?:pre:)?d:)(.+)", scope)
            if match:
                target = key(match[2])
                if target is None:
                    continue
                scope = match[1] + target
            else:
                require(re.fullmatch(r"(?:pre:)?(?:\*|g:.+)", scope))
            rules[scope] = group
        phase["rules"] = rules
    if raw.get("dashboard") is not None:
        for layout in raw["dashboard"]["layouts"]:
            widgets = []
            for widget in layout["widgets"]:
                if widget["kind"] in ("Gerät", "Messwert"):
                    old, sep, metric = widget["target"].partition(":")
                    require(
                        (bool(sep) and bool(metric))
                        if widget["kind"] == "Messwert"
                        else not sep
                    )
                    target = key(old)
                    if target is None:
                        continue
                    widget["target"] = target + sep + metric
                widgets.append(widget)
            layout["widgets"] = widgets
    for event in raw.get("incidents", []):
        old = event["device"]
        if old > 0:
            event["device"] = refs.get(old, 0) if drop else refs[old]
        else:
            require(old == 0 or -508 <= old <= -501)


def validate(data):
    require(len(data) <= MAX_BYTES)
    raw = json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)
    guard_text(raw)
    require(type(raw["version"]) == int)
    require(all(set(x) <= set(Item.model_fields) for x in raw["devices"]))
    doc = Bundle.model_validate_json(data, strict=True)
    require(doc.name.strip())
    require(len(doc.plan.phases) <= 128 and len(doc.plan.tasks) <= 5000)
    require(phases.validate_plan(doc.plan, doc.plan.start))
    if doc.dashboard is not None:
        try:
            from .widgets import Settings as Dashboard
        except ModuleNotFoundError:
            raise ValueError("Dashboardversion nicht unterstützt") from None
        doc.dashboard = Dashboard.model_validate(doc.dashboard, strict=True).model_dump(
            mode="json"
        )
    items = {d.id: d for d in doc.devices}
    require(len(items) == len(doc.devices))
    networks = {n.name for n in doc.settings.networks}
    require(len(networks) == len(doc.settings.networks))
    for n in doc.settings.networks:
        if n.anchor is not None:
            require("Ping" in items[n.anchor].checks)
    graph = {}
    for d in doc.devices:
        require(d.production == doc.source and d.kind in KINDS)
        require(not d.segment or d.segment in networks)
        require(
            set(d.options) <= OPTIONS
            and not any(SECRET.search(s) for pair in d.variables.items() for s in pair)
        )
        checks = set(d.checks)
        require(len(checks) == len(d.checks) and checks <= set(CHECKS))
        require(checks == {"Demo"} if doc.demo else "Demo" not in checks)
        if d.profile in ("Sony", "Hisense") or checks & {"Sony", "Hisense"}:
            require(not d.host and checks <= {"Sony", "Hisense", "Modul"})
        if d.source is not None:
            require(items[d.source].kind in KINDS[6:8])
        graph[d.id] = parents(d.model_dump())
        require(graph[d.id] <= items.keys())
    TopologicalSorter(graph).prepare()
    for e in doc.incidents:
        require(e.start <= e.end and (e.ack is None or e.start <= e.ack))
    raw = doc.model_dump(mode="json")
    remap_refs(raw, {i: i for i in items})
    return raw


def encode(data):
    return json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def export(db, pid, history=False):
    row = db.execute(
        "SELECT name,demo,settings FROM productions WHERE id=?", (pid,)
    ).fetchone()
    if not row:
        raise HTTPException(404, "Produktion nicht gefunden")
    devices = []
    for i, cfg in db.execute("SELECT id,config FROM devices ORDER BY id"):
        d = json.loads(cfg)
        if d["production"] != pid:
            continue
        d["options"] = {k: v for k, v in d.get("options", {}).items() if k in OPTIONS}
        d["variables"] = {
            k: v
            for k, v in d.get("variables", {}).items()
            if not SECRET.search(k) and not SECRET.search(v)
        }
        devices.append(dict(d, id=i))
    saved = db.execute(
        "SELECT value FROM preferences WHERE pid=? AND section='dashboard'", (pid,)
    ).fetchone()
    data = dict(
        format="StageWatch.Produktion",
        version=1,
        source=pid,
        name=row[0],
        demo=bool(row[1]),
        settings=json.loads(row[2]),
        devices=devices,
        plan=phases.load(db, pid)["plan"],
        system=system_metrics.config(db, pid).model_dump(mode="json"),
        dashboard=json.loads(saved[0]) if saved else None,
    )
    if history:
        cursor = db.execute(
            """SELECT device,name,level,reason,start,end,ack,closure,phase FROM incidents
                    WHERE production=? AND end IS NOT NULL ORDER BY id LIMIT 20001""",
            (pid,),
        )
        data["incidents"] = [dict(e) for e in cursor]
    remap_refs(data, {d["id"]: d["id"] for d in devices}, drop=True)
    return encode(data)


def create(db, raw, name, actor):
    title = Production(name=name or raw["name"]).name
    guard_text(title)
    if any(
        row[0].casefold() == title.casefold()
        for row in db.execute("SELECT name FROM productions")
    ):
        raise HTTPException(
            409, "Name bereits vergeben. Bitte einen anderen Namen wählen."
        )
    with db:
        pid = db.execute(
            "INSERT INTO productions(name,demo,mode) VALUES(?,?,?)",
            (title, raw["demo"], "active" if raw["demo"] else "draft"),
        ).lastrowid
        refs = {
            d["id"]: db.execute("INSERT INTO devices(config) VALUES('{}')").lastrowid
            for d in raw["devices"]
        }
        remap_refs(raw, refs)
        for d in raw["devices"]:
            target = refs[d.pop("id")]
            d["production"] = pid
            d["dependencies"] = [refs[i] for i in d["dependencies"]]
            for field in ("switch", "source"):
                if d[field] is not None:
                    d[field] = refs[d[field]]
            db.execute(
                "UPDATE devices SET config=? WHERE id=?", (json.dumps(d), target)
            )
        db.execute(
            "UPDATE productions SET settings=? WHERE id=?",
            (json.dumps(raw["settings"]), pid),
        )
        now = int(time.time())
        db.execute(
            "INSERT INTO operations(pid,plan,active,since) VALUES(?,?,?,?)",
            (pid, json.dumps(raw["plan"]), raw["plan"]["start"], now),
        )
        db.execute(
            "INSERT INTO system_settings(pid,settings) VALUES(?,?)",
            (pid, json.dumps(raw["system"])),
        )
        if raw["dashboard"] is not None:
            db.execute(
                "INSERT INTO preferences(pid,section,value) VALUES(?,'dashboard',?)",
                (pid, json.dumps(raw["dashboard"])),
            )
        db.executemany(
            """INSERT INTO incidents(production,device,name,level,reason,start,end,ack,closure,phase)
            VALUES(:pid,:device,:name,:level,:reason,:start,:end,:ack,:closure,:phase)""",
            [dict(e, pid=pid) for e in raw["incidents"]],
        )
        db.execute(
            "INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
            (now, pid, "Produktionsimport", actor),
        )
    return dict(id=pid, name=title, demo=raw["demo"])


def install(app):
    slots = None

    def checked(fn, *args):
        try:
            return fn(*args)
        except (
            ValueError,
            TypeError,
            KeyError,
            OverflowError,
            AttributeError,
            RecursionError,
            sqlite3.IntegrityError,
        ):
            raise HTTPException(
                422,
                "Produktionsdatei prüfen. Format, Größe, Verweise oder sensible Felder sind ungültig.",
            ) from None

    async def parse(data):
        nonlocal slots
        if slots is None:
            slots = asyncio.Semaphore(2)
        async with slots:
            return await asyncio.to_thread(checked, validate, data)

    async def add(data, name, request):
        from .main import changed

        raw = await parse(data)
        result = checked(create, app.state.db, raw, name, request.state.name)
        changed()
        return result

    @app.get("/api/transfer/{pid}")
    async def download(pid: int, history: bool = False):
        data = checked(export, app.state.db, pid, history)
        await parse(data)
        return Response(
            data,
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="StageWatch-{pid}.json"'
            },
        )

    @app.post("/api/transfer/import")
    async def upload(request: Request, name: str = ""):
        data = bytearray()
        async for part in request.stream():
            if len(data) + len(part) > MAX_BYTES:
                raise HTTPException(413, "Datei größer als 8 MiB")
            data.extend(part)
        return await add(bytes(data), name, request)

    @app.post("/api/transfer/{pid}/copy")
    async def copy(pid: int, request: Request, name: str):
        data = checked(export, app.state.db, pid, False)
        return await add(data, name, request)
