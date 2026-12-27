"""Plan changes from a bounded snapshot. Only StageWatch persists changes."""

import asyncio
import json
import os
import re
import time
import socket
import psutil
from collections import Counter
from ipaddress import IPv4Address, IPv4Network

import httpx
from fastapi import HTTPException

from . import local_apps
from .inventory import Device, Settings
from .telemetry import Round, enabled

# Explicit template aliases. Never match a numbered device by list position.
MODULES = {
    "Blackmagic ATEM 2 M/E Constellation HD": ("atem_constellation_2me", "ATEM"),
    "Blackmagic ATEM SDI Pro ISO": ("atem_sdi_pro_iso", "ATEM ISO"),
    "BirdDog PLAY 1": ("BirdDog_NDI", "BirdDog"),
    "BirdDog PLAY 2": ("BirdDog_NDI_2", "BirdDog"),
    "Sony Alpha 7 IV 1": ("Sony_Alpha", "Sony"),
    "Sony Alpha 7 IV 2": ("Sony_Alpha_2", "Sony"),
    "Hisense Smart TV FOH": ("Hisense", "Hisense"),
    "Midas M32R Live": ("M32", "Modul"),
    "QLab": ("QLAB", "Modul"),
}
SOURCES = {"Oberfläche": "Stream Decks", "Timer-Client": "Timer-Clients"}
PING = re.compile(r"Swissonic Stage Router 2 MKII|Elgato Network Dock [1-9][0-9]*")


def norm(s):
    return re.sub(r"[ _-]+", " ", s.strip().casefold())


def snapshot(db, pid):
    row = db.execute(
        "SELECT demo,mode,settings FROM productions WHERE id=?", (pid,)
    ).fetchone()
    if not row or row[0] or row[1] != "active":
        raise HTTPException(409, "Nur für aktive reale Produktionen verfügbar.")
    phase = db.execute(
        "SELECT active,plan FROM operations WHERE pid=?", (pid,)
    ).fetchone()
    base = (
        next(
            (p["base"] for p in json.loads(phase[1])["phases"] if p["id"] == phase[0]),
            None,
        )
        if phase
        else None
    )
    if base in (None, 3):
        raise HTTPException(
            409, "Einrichtung bei Show oder unbekannter Phase gesperrt."
        )
    items = {
        i: json.loads(raw)
        for i, raw in db.execute(
            "SELECT id,config FROM devices WHERE json_extract(config,'$.production')=? ORDER BY id",
            (pid,),
        )
    }
    return Settings.model_validate_json(row[2]).model_dump(mode="json"), items, phase[0]


def connected_networks():
    try:
        return [
            IPv4Network((addr.address, addr.netmask), strict=False)
            for addresses in psutil.net_if_addrs().values()
            for addr in addresses
            if addr.family == socket.AF_INET and addr.netmask
        ]
    except (OSError, ValueError, psutil.Error):
        return []


async def collect(c):
    sources = {"networks": await asyncio.to_thread(connected_networks)}
    notes = []
    async with httpx.AsyncClient(
        trust_env=False, follow_redirects=False, timeout=3
    ) as client:
        batch = Round(client)

        async def read(title, url, field=None, token=""):
            try:
                data = (await batch.read(url, token)).json()
                rows = data[field] if field else data
                if not isinstance(rows, list) or not all(
                    isinstance(x, dict) for x in rows
                ):
                    raise ValueError()
                sources[title] = rows
                notes.append(f"{title} · {len(rows)}")
            except (httpx.HTTPError, TimeoutError, KeyError, ValueError, TypeError):
                notes.append(title + " · Abruf nicht möglich")

        jobs = []
        if c["companion"] and c["companion_port"]:
            base = f"http://{c['companion']}:{c['companion_port']}"
            jobs.append(read("Companion", base + "/api/connections"))
            token = os.getenv("STAGEWATCH_SURFACE_TOKEN")
            if token and os.getenv("STAGEWATCH_COMPANION_ORIGIN") == base:
                jobs.append(
                    read("Stream Decks", base + "/api/v2/surfaces/v1", "data", token)
                )
            else:
                notes.append("Stream Decks · Companion-Lesefreigabe fehlt")
        else:
            notes.append("Companion · Adresse oder Port fehlt")
        if c["timer_port"]:
            jobs.append(
                read(
                    "Timer-Clients",
                    f"http://127.0.0.1:{c['timer_port']}/api/state",
                    "devices",
                )
            )
        else:
            notes.append("Show-Timer · Port fehlt")
        apps, *_ = await asyncio.gather(asyncio.to_thread(local_apps.detect), *jobs)
    notes.append(
        "Mac · "
        + (
            ", ".join(
                n + ("" if a["running"] else " (installiert)") for n, a in apps.items()
            )
            or "keine Apps erkannt"
        )
    )
    return sources, notes, apps


def plan(state, sources, notes, apps):
    c, items, _ = state
    claims = Counter(
        norm(MODULES.get(x["name"], (x["name"],))[0]) for x in items.values()
    )
    counts = Counter(norm(x["name"]) for x in items.values())
    changes = {}
    rows = []
    modules = sources.get("Companion", [])
    for i, old in items.items():
        d = Device.model_validate(old).model_dump(mode="json")
        name = d["name"]
        checks = d["checks"]
        label = d["instance"]
        protected = d["profile"] in ("Sony", "Hisense")
        can = not d["maintenance"] and counts[norm(name)] == 1
        why = ""
        problem = False
        source = next((k for k in SOURCES if k in checks), None)
        if source:
            title = SOURCES[source]
            pool = sources.get(title, [])
            matches = [
                x
                for x in pool
                if isinstance(x.get("name"), str) and norm(x["name"]) == norm(name)
            ]
            if not label and can and len(matches) == 1:
                key = matches[0].get("id")
                if (
                    isinstance(key, (str, int))
                    and not isinstance(key, bool)
                    and 0 < len(str(key).strip()) <= 100
                    and sum(str(x.get("id")) == str(key) for x in pool) == 1
                    and not any(
                        x.get("instance") == str(key) and source in x["checks"]
                        for x in items.values()
                    )
                ):
                    d["instance"] = str(key)
            matched = [x for x in pool if str(x.get("id")) == d["instance"]]
            if not d["instance"]:
                why = (
                    "Surface-ID fehlt" if source == "Oberfläche" else "Client-ID fehlt"
                )
            elif not matched:
                problem = True
                why = "ID aktuell nicht bestätigt"
            else:
                problem = (
                    matched[0].get(
                        "online" if source == "Timer-Client" else "isConnected"
                    )
                    is False
                )
        elif (
            name in MODULES
            or "Modul" in checks
            or (not checks and d["kind"] == "Companion-Verbindung")
        ):
            target, adapter = MODULES.get(name, (name, "Modul"))
            matches = [
                x
                for x in modules
                if isinstance(x.get("label"), str)
                and norm(x["label"]) in {norm(target), norm(name)}
            ]
            if (
                can
                and len(matches) == 1
                and claims[norm(target)] == 1
                and matches[0].get("enabled", True) is True
                and (not label or label == matches[0]["label"])
                and checks in ([], ["Modul"])
                and not d["variables"]
                and not d["options"]
                and (not protected or adapter == d["profile"])
                and not d["host"]
            ):
                value = matches[0]["label"]
                if 0 < len(value) <= 100 and not any(
                    j != i and x.get("instance") == value for j, x in items.items()
                ):
                    d["instance"] = value
                    d["checks"] = [adapter]
                    if adapter == "BirdDog":
                        d["options"] = {"decoderVia": "companion"}
            confirmed = [x for x in modules if x.get("label") == d["instance"]]
            if len(confirmed) == 1:
                status = confirmed[0].get("status")
                cat = status.get("category") if isinstance(status, dict) else None
                problem = (
                    cat in ("error", "warning") or confirmed[0].get("enabled") is False
                )
                if cat not in ("good", "ok"):
                    why = "Modulstatus: " + {
                        "error": "Fehler",
                        "warning": "Warnung",
                    }.get(str(cat), "unbekannt")
            elif d["instance"]:
                problem = True
                why = "Modul aktuell nicht bestätigt"
        elif "Companion" in checks or "Show-Timer" in checks:
            problem = (
                "Companion" if "Companion" in checks else "Timer-Clients"
            ) not in sources
        if can and not protected and not checks and not d["checks"] and not label:
            if (
                local_apps.canonical(name) in apps
                and d["kind"] == "Lokale Anwendung"
                and any(
                    items.get(k, {}).get("name") == "Haupt-MacBook"
                    for k in d["dependencies"]
                )
            ):
                d["checks"] = ["Mac-Prozess"]
            elif PING.fullmatch(name) and d["kind"] == "Netzwerkgerät" and d["host"]:
                ip = IPv4Address(d["host"])
                if (
                    any(
                        ip in net
                        and ip not in (net.network_address, net.broadcast_address)
                        for net in sources.get("networks", [])
                    )
                    and ip.is_private
                    and not (
                        ip.is_loopback
                        or ip.is_link_local
                        or ip.is_reserved
                        or ip.is_unspecified
                    )
                    and sum(x.get("host") == d["host"] for x in items.values()) == 1
                ):
                    d["checks"] = ["Ping"]
        ready = any(enabled(k, d, c) for k in d["checks"])
        if source and SOURCES[source] not in sources and d["instance"]:
            problem = True
        if "Mac-Prozess" in d["checks"]:
            status = apps.get(local_apps.canonical(name))
            problem = not status or not status["running"]
            why = "Prozess läuft" if not problem else "Prozess nicht bestätigt"
        if not ready and not why:
            if name.startswith("Magewell"):
                why = "Decoder prüfen und IP oder Companion-Instanz wählen"
            elif name.startswith("Shure QLXD"):
                why = "Empfänger und IP zuordnen"
            elif name.startswith("Netgear"):
                why = "Switch-Adresse und Lesezugang prüfen"
            elif d["kind"] == "Timecode-Signal":
                why = "Timecode-Quelle wählen"
            elif d["kind"] == "Netzwerkstream":
                why = "NDI-Signalquelle zuordnen"
        if (
            any(
                d[k] != old.get(k, {} if k == "options" else None)
                for k in ("instance", "checks", "options")
            )
            and can
            and ready
        ):
            changes[i] = Device.model_validate(d)
        if not ready and not why:
            why = (
                "Adresse oder Prüfung wählen" if not d["host"] else "Prüfung auswählen"
            )
        detail = " · ".join(
            filter(None, [", ".join(d["checks"]), d["instance"] or d["host"], why])
        )
        rows.append(
            dict(
                id=i,
                name=name,
                detail=detail,
                changed=i in changes,
                group="open" if not ready else "problem" if problem else "ready",
            )
        )
    return changes, dict(rows=rows, notes=notes)


async def apply(db, pid, actor, authorize=lambda: True):
    state = snapshot(db, pid)
    changes, report = plan(state, *await collect(state[0]))
    if not authorize():
        raise HTTPException(403)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if snapshot(db, pid) != state:
            raise HTTPException(409, "Konfiguration geändert. Bitte erneut starten.")
        now = int(time.time())
        for i, d in changes.items():
            db.execute(
                "UPDATE devices SET config=? WHERE id=?", (d.model_dump_json(), i)
            )
            db.execute(
                "UPDATE incidents SET end=?,closure='Einrichtung' WHERE device=? AND end IS NULL",
                (now, i),
            )
        if changes:
            db.execute(
                "INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
                (
                    now,
                    pid,
                    "Automatische Einrichtung " + json.dumps(list(changes)),
                    actor,
                ),
            )
    return report
