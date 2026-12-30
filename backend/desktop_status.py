"""Small, read-only summaries for the bundled Mac app's private status pipe."""

import re
import time

from . import phases, light_agent, lacp
from .main import annotate, devices, productions
from .online import dashboard_online


def _reason(text):
    # Only send known categories, never raw log text or user-defined metric values.
    if re.fullmatch(r"LACP bond0 · (?:Keine aktive Leitung|Status nicht lesbar|Redundanz verloren \(\d+/\d+\)(?: · en\d+(?:, en\d+)* inaktiv)?)", text or ""):
        return text
    if text in ("Netzwerk", "Kommunikation", "Signal", "Betrieb", "Veraltet",
                "Timecode · Signalverlust", "Timecode · Stillstand", "Folgefehler"):
        return text
    labels = [label for label in phases.LABELS.values()
              if any(part.strip() == label or part.strip().startswith(label + " ")
                     for part in (text or "").split(","))]
    return "Erwartung · " + ", ".join(labels) if labels else "Technischer Zustand"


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
            incomplete=False,
            incidentLevel=None,
            critical=0,
            firstCritical=None,
            recording=0,
            required=0,
            alerts=[],
            issues=[],
        )
        if mode == "active":
            operations[pid] = ops
            active[pid] = phase

    names = {}
    preferences = {}
    items = devices(db)
    annotate(state, items, {p["id"]: p["settings"] for p in productions(db)}, now)
    for device in items:
        pid = device["production"]
        summary = summaries[pid]
        summary["total"] += 1
        if pid not in active:
            continue
        key = device["id"]
        names[pid, key] = device["name"]
        preferences[key] = device.get("alerts", "all")
        ops = operations[pid]
        if summary["demo"]:
            phases.simulate(device, ops["scene"])
        phases.timecode_status(device, ops, now)
        summary["online"] += dashboard_online(device, now)
        assessment = phases.evaluate(device, active[pid], ops["plan"], now, demand=ops["demand"])
        if assessment["required"] and assessment["state"] != "Erfüllt":
            summary["incomplete"] = True
        if any(r["key"] == "rec" for r in assessment["rules"]) and "rec" in phases.capabilities(device)[0]:
            summary["required"] += 1
            summary["recording"] += _recording(device, now)

    # Do not let a running simulation alert the operator over a real production.
    real = {pid for pid in active if not summaries[pid]["demo"]}
    audible = []
    for row in db.execute(
        """SELECT id,production,device,level,ack,mute,reason FROM incidents
           WHERE end IS NULL ORDER BY id DESC"""
    ):
        iid, pid, device, level, ack, mute, reason = row
        if pid not in active:
            continue
        summary = summaries[pid]
        if level in phases.LEVELS and (
            summary["incidentLevel"] is None
            or phases.LEVELS.index(level) > phases.LEVELS.index(summary["incidentLevel"])
        ):
            summary["incidentLevel"] = level
        # Open incidents already include phase rules, delay and escalation.
        # Acknowledging or muting affects notifications only.
        summary["warnings"] += level == "warning"
        summary["errors"] += level == "error"
        if level == "critical":
            summary["critical"] += 1
            if summary["firstCritical"] is None:
                summary["firstCritical"] = iid
        if level in ("critical", "error", "warning"):
            name = names.get((pid, device), "System" if device and device < 0 else "Gerät")
            if device == lacp.DEVICE:
                name = "Mac · LACP"
            summary["issues"].append(dict(level=level, name=" ".join(name.split())[:128],
                                          reason=_reason(reason), acknowledged=ack is not None))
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

    for summary in summaries.values():
        summary["issues"].sort(key=lambda issue: phases.LEVELS.index(issue["level"]), reverse=True)
    real = {pid for pid in active if not summaries[pid]["demo"]}
    lights = light_agent.performance(d for d in items if d["production"] in real)
    return dict(productions=list(summaries.values()), audible=audible,
                wake=any(phases.keep_awake(active[pid]) for pid in real),
                lightWake=[row.get("sample", {}).get("wake", "unknown") for row in lights])
