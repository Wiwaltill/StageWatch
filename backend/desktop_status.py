"""Small, read-only summaries for the bundled Mac app's private status pipe."""

import time

from . import phases
from .main import devices
from .telemetry import summarize


def _recording(device, now):
    """Apply the same freshness, pending and connection checks as Recording."""
    if device["maintenance"] or device["stale"]:
        return False
    sources = [k for k in device["checks"] if k in ("Sony", "ATEM ISO", "Demo")]
    if len(sources) != 1:
        return False
    key = sources[0]
    source = device["results"].get(key)
    if not source or source["communication"] != "ok":
        return False
    if key == "Sony" and source["metrics"].get("connected") != "true":
        return False
    return phases.measure(device, {"key": "rec"}, now) is True


def snapshot(state):
    """No scheduler, adapter, history or browser session is needed for this view."""
    now = int(time.time())
    db = state.db
    summaries = {}
    operations = {}
    active = {}
    for pid, name, mode, demo in db.execute(
        "SELECT id,name,mode,demo FROM productions ORDER BY demo,id"
    ):
        ops = phases.load(db, pid)
        phase = phases.phase(ops)
        summaries[pid] = dict(
            id=pid,
            name=name,
            mode=mode,
            demo=bool(demo),
            phase=phase["name"],
            total=0,
            online=0,
            warnings=0,
            errors=0,
            incidentLevel=None,
            critical=0,
            firstCritical=None,
            recording=0,
            required=0,
            alerts=[],
        )
        if mode == "active":
            operations[pid] = ops
            active[pid] = phase

    preferences = {}
    for device in devices(db):
        pid = device["production"]
        summary = summaries[pid]
        summary["total"] += 1
        if pid not in active:
            continue
        key = device["id"]
        preferences[key] = device.get("alerts", "all")
        # Only the temporary inventory copy is annotated. Never write into state.values.
        readings = state.values.get(key, ({}, None, None))[0]
        device.update(summarize(device, readings, now), results=readings)
        ops = operations[pid]
        if summary["demo"]:
            phases.simulate(device, ops["scene"])
        phases.timecode_status(device, ops, now)
        status = device["status"]
        summary["online"] += status == "ok"
        summary["warnings"] += status == "warning"
        summary["errors"] += status == "error"
        if "rec" in phases.capabilities(device)[0]:
            rules, _ = phases.resolve(device, active[pid], ops["plan"], False)
            if any(r["key"] == "rec" for r in rules):
                summary["required"] += 1
                summary["recording"] += _recording(device, now)

    # Do not let a running simulation alert the operator over a real production.
    real = {pid for pid in active if not summaries[pid]["demo"]}
    audible = []
    for row in db.execute(
        """SELECT id,production,device,level,ack,mute FROM incidents
           WHERE end IS NULL ORDER BY id DESC"""
    ):
        iid, pid, device, level, ack, mute = row
        if pid not in active:
            continue
        summary = summaries[pid]
        if level in phases.LEVELS and (
            summary["incidentLevel"] is None
            or phases.LEVELS.index(level) > phases.LEVELS.index(summary["incidentLevel"])
        ):
            summary["incidentLevel"] = level
        if level == "critical":
            summary["critical"] += 1
            if summary["firstCritical"] is None:
                summary["firstCritical"] = iid
        visibility = preferences.get(device, "all")
        if (
            (real and pid not in real)
            or ack is not None
            or (mute is not None and mute > now)
            or visibility == "off"
            or (visibility == "error" and level not in ("critical", "error"))
        ):
            continue
        alert = dict(id=iid, level=level)
        if active[pid].get("sound"):
            audible.append(alert)
        if level in ("critical", "error", "warning"):
            summary["alerts"].append(alert)

    return dict(productions=list(summaries.values()), audible=audible)
