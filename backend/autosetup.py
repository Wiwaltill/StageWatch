"""Plan changes from a bounded snapshot. Only StageWatch persists changes."""

import asyncio
import json
import os
import re
import time
from collections import Counter
from contextlib import ExitStack

from ipaddress import IPv4Address

import httpx
from fastapi import HTTPException

from . import light_agent, mac_learning, local_apps, discovery, ndi, timecode_setup, surfaces
from .networks import connected_networks
from .inventory import Device, Settings
from .check_defaults import prepared_checks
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


def atem_addresses(rows):
    for row in rows:
        config = row.get("config")
        label = row.get("label")
        if (row.get("moduleId") != "bmd-atem" or row.get("enabled") is not True
                or not isinstance(config, dict) or config.get("bonjourHost")
                or not isinstance(label, str) or not 1 <= len(label.strip()) <= 80
                or not isinstance(config.get("host"), str)):
            continue
        try:
            ip = IPv4Address(config["host"])
        except ValueError:
            continue
        if not (ip.is_multicast or ip.is_unspecified or ip.is_reserved or ip.is_loopback):
            yield {"label": label.strip(), "host": str(ip)}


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
                if title == "ATEM":
                    rows = list(atem_addresses(rows))
                sources[title] = rows
                notes.append(f"{title} · {len(rows)}")
            except (httpx.HTTPError, TimeoutError, KeyError, ValueError, TypeError):
                notes.append(title + " · Abruf nicht möglich")

        jobs = []
        if c["companion"] and c["companion_port"]:
            base = f"http://{c['companion']}:{c['companion_port']}"
            jobs.append(read("Companion", base + "/api/connections"))
            token = surfaces.credential(base)
            if token:
                jobs.append(read("ATEM", base + "/api/v2/connections/v1?include_config=true", "data", token))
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


def decoder_adapter(d):
    if d.get("profile") not in ("", "Decoder") or d.get("kind") != "Netzwerkgerät":
        return None
    if re.match(r"^BirdDog PLAY\b", d["name"], re.I):
        return "BirdDog"
    if re.match(r"^Magewell Pro Convert\b", d["name"], re.I):
        return "Magewell"
    return None


def direct_decoder(d, adapter, items):
    d.checks = [adapter, "Ping"]
    d.options["decoderVia"] = "api"
    d.instance = ""
    d.dependencies = [i for i in d.dependencies if "Companion" not in items.get(i, {}).get("checks", [])]
    return d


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
        decoder = decoder_adapter(d)
        if (decoder and can and d["host"] and checks in ([], ["Ping"], [decoder], [decoder, "Ping"])
                and d["options"].get("decoderVia") != "companion"):
            d = direct_decoder(Device.model_validate(d), decoder, items).model_dump(mode="json")
            why = "Direkte Geräte-API und Ping"
        elif source:
            title = SOURCES[source]
            pool = sources.get(title, [])
            matches = [
                x
                for x in pool
                if isinstance(x.get("name"), str) and norm(x["name"]) == norm(name)
            ]
            if source == "Oberfläche" and surfaces.model(name):
                matches = surfaces.matches(name, pool, items)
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
        elif (set(checks) & {"ATEM", "ATEM ISO"}
              or MODULES.get(name, ("", ""))[1] in ("ATEM", "ATEM ISO")):
            target, adapter = MODULES.get(name, (name, checks[0] if checks else ""))
            if len(checks) == 1 and checks[0] in ("ATEM", "ATEM ISO"):
                adapter = checks[0]
            matches = [
                x for x in sources.get("ATEM", [])
                if (x["label"] == label if label else norm(x["label"]) in {norm(target), norm(name)})
            ]
            if (can and not protected and checks in ([], ["Modul"], [adapter])
                    and not (checks == ["Modul"] and (d["variables"] or d["options"]))
                    and (d["host"] or len(matches) == 1)):
                if not d["host"]:
                    entry = matches[0]
                    if not any(j != i and (x["instance"] == entry["label"]
                               or norm(x["name"]) == norm(entry["label"])
                               or x["host"] == entry["host"]) for j, x in items.items()):
                        d["host"] = entry["host"]
                        d["instance"] = entry["label"]
                        if name in MODULES:
                            d["name"] = entry["label"]
                if d["host"]:
                    d["checks"] = [adapter]
                    d["kind"] = "Netzwerkgerät"
                    d["dependencies"] = [
                        j for j in d["dependencies"]
                        if "Companion" not in items.get(j, {}).get("checks", [])
                    ]
            if not d["host"]:
                why = "ATEM-IP ergänzen oder Companion-Lesefreigabe und Namen prüfen"
            elif adapter in d["checks"]:
                why = "Direkt · " + d["host"]
        elif (
            (name in MODULES and not decoder)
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
        prepared = prepared_checks(name, d["kind"])
        if can and prepared and not protected and not label and not d["checks"] and not d["host"]:
            d["checks"] = prepared
        ready = any(enabled(k, d, c) for k in d["checks"])
        if source and SOURCES[source] not in sources and d["instance"]:
            problem = True
        if "Mac-Prozess" in d["checks"]:
            status = apps.get(local_apps.canonical(name))
            problem = not status or not status["running"]
            why = "Prozess läuft" if not problem else "Prozess nicht bestätigt"
        if not ready and not why:
            if decoder:
                why = "Decoder-IP für Geräte-API und Ping ergänzen"
            elif any(k.startswith("Agent · ") for k in d["checks"]):
                why = "Agent · Licht-Mac und lokale Empfangsadresse ergänzen"
            elif name == "grandMA3 onPC":
                why = "Passiver OSC-Empfang · Licht-Mac, lokale IP und Port fehlen"
            elif name == "grandMA3 DMX-Key":
                why = "Kein eigener USB-Status im grandMA3-Export"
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
                for k in ("instance", "checks", "options", "host", "kind", "dependencies", "name")
            )
            and can
            and (ready or (prepared and d["checks"] == prepared and not d["host"]))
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


def enabled_discovery(db, pid):
    return (
        db.execute(
            "SELECT 1 FROM preferences WHERE pid=? AND section='networkDiscovery' AND value='true'",
            (pid,),
        ).fetchone()
        is not None
    )


def set_discovery(db, pid, actor, active):
    if active:
        snapshot(db, pid)
    with db:
        db.execute(
            "INSERT OR REPLACE INTO preferences(pid,section,value) VALUES(?, 'networkDiscovery', ?)",
            (pid, json.dumps(active)),
        )
        db.execute(
            "INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
            (int(time.time()), pid, "Netzsuche " + ("ein" if active else "aus"), actor),
        )


async def apply(
    db, pid, actor, authorize=lambda: True, *, network_only=False, readings=None
):
    state = snapshot(db, pid)
    items = state[1]
    observed = {}
    if network_only:
        hits, notes = await discovery.discover(items, observed)
        changes = {}
        report = {"rows": [], "notes": []}
    else:
        results, (hits, notes) = await asyncio.gather(
            collect(state[0]), discovery.discover(items)
        )
        changes, report = plan(state, *results)
        if any(d["kind"] == "Netzwerkstream" for d in items.values()):
            ndi.assign(items, await ndi.browse(), changes, report)
        await timecode_setup.assign(items, changes, report)
    report["notes"].extend(notes)
    # A linked, paired Mac moves only after a fresh agent proof.
    paired = {int(section.split(":")[1]) for (section,) in db.execute(
        "SELECT section FROM preferences WHERE pid=? AND section LIKE 'lightPair:%'", (pid,)
    ) if section.split(":")[1].isdigit()}
    for i, (address, source) in hits.items():
        if i in paired:
            continue
        if i in changes and changes[i].host:
            continue
        d = Device.model_validate(items[i])
        d.host = IPv4Address(address)
        adapter = decoder_adapter(items[i])
        if not items[i]["host"]:
            if adapter:
                direct_decoder(d, adapter, items)
            else:
                d.checks = d.checks or prepared_checks(d.name, d.kind) or ["Ping"]
        changes[i] = d
        row = dict(
            id=i,
            name=d.name,
            detail=f"{source} · {address} · " + ", ".join(d.checks),
            changed=True,
            group="ready",
        )
        if network_only:
            report["rows"].append(row)
        else:
            next(x for x in report["rows"] if x["id"] == i).update(row)
    if network_only and not enabled_discovery(db, pid):
        raise HTTPException(409, "Netzsuche deaktiviert")
    if not authorize():
        raise HTTPException(403)
    learned = set()
    with ExitStack() as stack:
        if network_only and readings is not None:
            for i, address, name, confirmed in mac_learning.candidates(
                items, observed, readings, int(time.time())
            ):
                if i in changes or i in paired:
                    continue
                context = mac_learning.bind_profile(
                    dict(items[i], id=i), address, name, confirmed
                )
                if not stack.enter_context(context):
                    continue
                d = Device.model_validate(items[i])
                d.options["discoveryMac"] = address
                changes[i] = d
                learned.add(i)
                report["rows"].append(
                    dict(
                        id=i,
                        name=d.name,
                        detail="MAC-Adresse erkannt",
                        changed=True,
                        group="ready",
                    )
                )
        return persist(db, pid, actor, state, changes, report, learned)


def persist(db, pid, actor, state, changes, report, learned=()):
    with db:
        db.execute("BEGIN IMMEDIATE")
        if snapshot(db, pid) != state:
            raise HTTPException(409, "Konfiguration geändert. Bitte erneut starten.")
        now = int(time.time())
        for i, d in changes.items():
            db.execute(
                "UPDATE devices SET config=? WHERE id=?", (d.model_dump_json(), i)
            )
            if i in learned:
                continue
            db.execute(
                "UPDATE incidents SET end=?,closure='Einrichtung' WHERE device=? AND end IS NULL",
                (now, i),
            )
        for i, d in changes.items():
            if str(d.host) == state[1][i].get("host"):
                continue
            for child in light_agent.linked_devices(db, i, d, state[1], create=False):
                db.execute(
                    "UPDATE incidents SET end=?,closure='Einrichtung' WHERE device=? AND end IS NULL",
                    (now, child),
                )
                report["rows"].append(dict(id=child, name=state[1][child]["name"],
                                           detail="Adresse vom Licht-Mac übernommen",
                                           changed=True, group="ready"))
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
