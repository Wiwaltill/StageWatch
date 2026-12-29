"""Production-scoped expectations. Pure evaluation never sends device commands."""

import json
import time
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal

def keep_awake(phase):
    return phase["base"] in (2, 3, 4, 5)


LEVELS = ["info", "warning", "error", "critical"]
DEMO_RECORDERS = ("Media Server A", "Media Server B", "Videomischer")
NAMES = ["Aufbau", "Systemcheck", "Einlass", "Show", "Pause", "Showende", "Abbau"]
SCENES = [
    "Automatisch",
    "Aufbau",
    "Check bestanden",
    "Check fehlgeschlagen",
    "Einlass",
    "Showbeginn",
    "Aufnahme gestoppt",
    "Switch-Ausfall",
    "Batterie niedrig",
    "Pause",
    "Showende mit Aufnahme",
    "Abbau",
]
TASKS = {
    "Licht": "Showfile geladen|Backup vorhanden|DMX-Ausgabe geprüft|Lampentest durchgeführt|Timecode-Test durchgeführt",
    "Audio": "Funkmikrofone getestet|Batterien kontrolliert|Frequenzkoordination geprüft|Zuspielwege geprüft|PA-Funktion geprüft",
    "Video": "Kamerabilder kontrolliert|Kameras korrekt ausgerichtet|Speicherkarten kontrolliert|ISO-Aufnahme getestet|SSD-Kapazität kontrolliert|NDI-Signalwege geprüft|LED-Wand kontrolliert|FOH-Multiview kontrolliert",
    "Show-Control": "QLab-Workspace geladen|Show-Timer geprüft|Alle Anzeigen kontrolliert|Stream Decks getestet|Ablaufplan aktuell",
    "Infrastruktur": "Netzwerkverbindungen geprüft|Switch-Uplinks geprüft|Stromversorgung kontrolliert",
}
LABELS = {
    "optional": "Optional",
    "reach": "Erreichbar",
    "link": "Verbunden",
    "process": "App läuft",
    "messprotokoll": "Aktuelle Schallpegel-Messpunkte",
    "announced": "NDI online",
    "ready": "Betriebsbereit",
    "on": "Eingeschaltet",
    "off": "Ausgeschaltet",
    "rec": "Aufnahme läuft",
    "stop": "Aufnahme beendet",
    "input": "Signalempfang",
    "output": "Signalausgabe",
    "source": "Signalquelle",
    "hdmi": "HDMI-Eingang",
    "running": "Timecode läuft",
    "demand": "Timecode bei Bedarf",
    "min": "Minimum",
    "max": "Maximum",
    "age": "Max. Alter (s)",
}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Rule(Model):
    key: str
    metric: str = ""
    value: str = ""
    severity: Optional[Literal["info", "warning", "error", "critical"]] = None


class Phase(Model):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1, max_length=64)
    symbol: str = Field(min_length=1, max_length=8)
    color: str = Field(pattern=r"^#[a-fA-F0-9]{6}$")
    description: str = ""
    base: int = Field(ge=0, le=6)
    level: Literal["info", "warning", "error", "critical"]
    sound: bool = False
    escalate: int = Field(0, ge=0, le=86400)
    logInfo: bool = True
    grace: int = Field(0, ge=0, le=3600)
    delay: int = Field(0, ge=0, le=3600)
    recovery: int = Field(0, ge=0, le=3600)
    rules: dict[str, list[Rule]] = {}


class Task(Model):
    id: str
    title: str = Field(min_length=1)
    trade: str = Field(min_length=1)
    description: str = ""
    owner: str = ""
    priority: Literal["info", "warning", "error", "critical"] = "error"
    targets: list[str] = Field(min_length=1)


class Plan(Model):
    phases: list[Phase] = Field(min_length=1)
    start: str
    tasks: list[Task] = []
    general: dict[str, list[Rule]] = {}


def defaults(carnival):
    desc = [
        "Fehlende Geräte als Hinweis",
        "Alle erforderlichen Funktionen prüfen",
        "Aufnahmebereitschaft prüfen",
        "Aufnahme und Signale überwachen",
        "Infrastruktur und Recording überwachen",
        "Aufnahmen beenden und kontrollieren",
        "Zustände ohne reguläre Alarmierung erfassen",
    ]
    phases = [
        Phase(
            id=str(i),
            name=n,
            symbol="⚒✓⇥▶Ⅱ■⇤"[i],
            color=[
                "#82adc9",
                "#74ccde",
                "#8bdcab",
                "#fbb95a",
                "#ac9cff",
                "#6dd4c4",
                "#aab4c2",
            ][i],
            description=desc[i],
            base=i,
            level=["info", "error", "error", "critical", "error", "warning", "info"][i],
            grace=10 if i in (2, 3, 4) else 0,
            delay=3 if i in (2, 3, 4) else 0,
            recovery=3 if i in (2, 3, 4) else 0,
        )
        for i, n in enumerate(NAMES)
    ]
    tasks = []
    if carnival:
        for trade, titles in TASKS.items():
            for title in titles.split("|"):
                tasks.append(
                    Task(
                        id=str(len(tasks)),
                        title=title,
                        trade=trade,
                        targets=["1", "2", "3"],
                    )
                )
        tasks.append(
            Task(
                id="end",
                title="Aufnahmen und Dateisicherung kontrolliert",
                trade="Video",
                targets=["5"],
            )
        )
    return Plan(phases=phases, start="0", tasks=tasks).model_dump()


def migrate(db):
    if db.execute("pragma user_version").fetchone()[0] < 3:
        with db:
            db.execute("BEGIN")
            db.execute(
                "CREATE TABLE operations(pid INTEGER PRIMARY KEY REFERENCES productions(id) ON DELETE CASCADE, plan TEXT, active TEXT, since INTEGER, rev INTEGER DEFAULT 0, scene INTEGER DEFAULT 0,demand INTEGER DEFAULT 0)"
            )
            db.execute(
                "CREATE TABLE transitions(id INTEGER PRIMARY KEY,pid INTEGER,stamp INTEGER,previous TEXT,target TEXT,note TEXT)"
            )
            db.execute(
                "CREATE TABLE runs(id INTEGER PRIMARY KEY,pid INTEGER,started INTEGER,finished INTEGER,version INTEGER DEFAULT 0,data TEXT)"
            )
            for col in ["mute INTEGER", "closure TEXT", "phase TEXT"]:
                db.execute("ALTER TABLE incidents ADD COLUMN " + col)
            db.execute("PRAGMA user_version=3")


def ensure(db, pid, carnival=False):
    if not db.execute("SELECT 1 FROM operations WHERE pid=?", (pid,)).fetchone():
        plan = defaults(carnival)
        db.execute(
            "INSERT INTO operations(pid,plan,active,since) VALUES(?,?,?,?)",
            (pid, json.dumps(plan), plan["start"], int(time.time())),
        )


def load(db, pid):
    o = dict(db.execute("SELECT * FROM operations WHERE pid=?", (pid,)).fetchone())
    o["plan"] = json.loads(o["plan"])
    return o


def demo_metrics(name, scene, stamp):
    """Synthetic readings only for the existing simulated devices."""
    if name in DEMO_RECORDERS:
        active = scene in (0, 5, 9, 10)
        metrics = dict(recording=str(active).lower(), recording_available="true")
        if active:
            metrics["recording_time_seconds"] = str(stamp % 10800)
        return metrics
    if name == "Lichtpult":
        t = time.time()
        return dict(
            timecode=time.strftime("%H:%M:%S", time.gmtime(t))
            + f":{int(t * 25) % 25:02}",
            fps=25,
            running="true",
            source="Art-Net",
        )
    if name == "Stagebox A":
        return dict(battery="8" if scene == 8 else "95")
    return {}


def simulate(d, scene):
    if d["maintenance"] or d["checks"] != ["Demo"]:
        return
    from .telemetry import sample

    name = d["name"]
    if not scene:
        # Preserve the automatic adapter's actual failure cycle, timestamps and
        # cached readings. Never supply metrics for a lost or stale connection.
        r = d["results"].get("Demo")
        if r and not d["stale"] and r["communication"] == "ok":
            extra = demo_metrics(name, scene, r["stamp"])
            if extra:
                d["results"] = {"Demo": dict(r, metrics={**extra, **r["metrics"]})}
        return
    r = sample("ok", "ok", "ok")
    r["metrics"] = demo_metrics(name, scene, r["stamp"])
    if (scene in (1, 3, 11) and name in ("Stagebox B", "Dimmer Rack")) or (
        scene == 7
        and name in ("Core Switch", "Stagebox A", "Stagebox B", "LED Prozessor")
    ):
        r = sample("error")
    d["results"] = {"Demo": r}
    d["checked"] = r["stamp"]
    if r["network"] == "ok":
        d["success"] = r["stamp"]
    d.update(
        {k: r[k] for k in ("network", "communication", "operation", "signal")},
        status=r["network"],
        stale=False,
    )
    if scene == 7 and name in ("Stagebox A", "Stagebox B", "LED Prozessor"):
        d["blocked"] = ["Core Switch"]


def capabilities(d):
    checks = set(d["checks"])
    keys = ["optional"]
    metrics = set()
    if checks:
        keys.append("age")
    if checks & {"Ping", "TCP", "Demo", "Show-Timer", "Companion"}:
        keys.append("reach")
    if "Mac-Prozess" in checks:
        keys.append("process")
        from . import local_apps
        if local_apps.canonical(d.get("name", "")) == local_apps.schorsch.NAME:
            keys.append("messprotokoll")
    if "NDI-Quelle" in checks:
        keys.append("announced")
    if checks - {"Ping"}:
        keys.append("link")
    if checks & {"Demo", "Show-Timer", "Companion", "Sony", "Agent · grandMA3", "Agent · DMX-Key"}:
        keys.append("ready")
    if checks & {"Sony", "ATEM ISO"} or (
        "Demo" in checks and d["name"] in DEMO_RECORDERS
    ):
        keys += ["rec", "stop"]
        if "Sony" in checks:
            metrics.add("battery")
        metrics.update(["remaining_time_seconds", "recording_time_seconds"])
    if "Demo" in checks and d["name"] == "Stagebox A":
        metrics.add("battery")
    if checks & {"ArtTimeCode", "MIDI-Timecode"}:
        keys += ["running", "demand"]
    if checks & {"Magewell", "BirdDog"}:
        keys += ["source", "input"]
        if (
            d.get("options", {}).get("decoderVia") != "companion"
            and "reach" not in keys
        ):
            keys.append("reach")
        metrics.update(["fps", "temperature", "rxKbps"])
    if "NDI-Multiview" in checks:
        keys.append("output")
    if "Shure QLXD4" in checks:
        metrics.update(["battery_bars", "battery_percent", "battery_minutes"])
    if "Hisense" in checks:
        keys += ["on", "off", "hdmi"]
        metrics.add("volume")
    if "Timer-Client" in checks:
        metrics.add("requestIntervalMs")
    if "Modul" in checks:
        metrics.update(d["variables"])
        if "signal" in metrics:
            keys += ["input", "output"]
        if "source" in metrics:
            keys.append("source")
        if "running" in metrics and d["kind"] == "Timecode-Signal":
            keys += ["running", "demand"]
    if metrics:
        keys += ["min", "max"]
    return keys, sorted(metrics)


def resolve(d, p, plan, pre):
    keys, _ = capabilities(d)
    scopes = ["*", "g:" + d["trade"], "d:" + str(d["id"])]

    def supports(rules):
        return all(
            r["key"] in keys
            and (r["key"] not in ("min", "max") or r["metric"] in capabilities(d)[1])
            for r in rules
        )

    for scope in reversed(scopes):
        for prefix in (["pre:", ""] if pre else [""]):
            if prefix + scope in p["rules"] and (
                scope.startswith("d:") or supports(p["rules"][prefix + scope])
            ):
                return p["rules"][prefix + scope], {
                    "*": "Phase",
                    scopes[1]: "Gewerk",
                    scopes[2]: "Objekt",
                }[scope] + (" · Vorab" if prefix else "")
    if "*" in plan["general"] and supports(plan["general"]["*"]):
        return plan["general"]["*"], "Allgemein"
    b = p["base"]
    req = []
    if b in (0, 6):
        req = ["optional"]
    elif d["kind"] == "Timecode-Signal":
        req = ["demand"] if "demand" in keys else []
    elif b == 4 and ("Shure QLXD4" in d["checks"] or "QLXD" in d["name"]):
        req = ["optional"]
    else:
        if "process" in keys:
            req.append("process")
            if b == 3 and not pre and "messprotokoll" in keys:
                req.append("messprotokoll")
        if "announced" in keys:
            req.append("announced")
        links = set(d["checks"]) - {"Mac-Prozess", "NDI-Quelle", "Ping"}
        if "Ping" in d["checks"] and not d.get("options", {}).get("ifIndices"):
            links.discard("M4250")
        if links and "link" in keys:
            req.append("link")
        elif "reach" in keys:
            req.append("reach")
        if "rec" in keys:
            key = "stop" if b == 5 else "rec" if b in (3, 4) and not pre else "ready"
            if key in keys:
                req.append(key)
        elif "ready" in keys:
            req.append("ready")
        if "on" in keys and b != 5:
            req.append("on")
        if (b == 1 and set(d["checks"]) & {"BirdDog", "Magewell"}) or (
            b == 3 and "input" in keys
        ):
            req.append("output" if d["kind"] == "Netzwerkstream" and "output" in keys else "input")
        elif b in (1, 3) and "NDI-Multiview" in d["checks"]:
            req.append("output")
    rules = [dict(key=k) for k in req]
    if "hdmi" in keys and d["expected"] and b in (1, 2, 3, 4):
        rules.append(dict(key="hdmi", value=d["expected"]))
    if "Demo" in d["checks"] and d["name"] == "Stagebox A" and b in (1, 2, 3, 4):
        rules.append(dict(key="min", metric="battery", value="20", severity="warning"))
    return rules, "Automatisch"


def measure(d, r, now):
    k = r["key"]
    if k not in capabilities(d)[0]:
        return None
    if k in ("process", "messprotokoll", "announced"):
        from .telemetry import TTL

        adapter = "NDI-Quelle" if k == "announced" else "Mac-Prozess"
        result = d["results"].get(adapter)
        if not result or not 0 <= now - result["stamp"] <= TTL:
            return None
        if k == "messprotokoll":
            return result["metrics"].get("messprotokoll")
        if k == "process":
            return {"läuft": True, "nicht gestartet": False}.get(result["metrics"].get("Prozess"))
        visible = result["metrics"].get("announced")
        return visible if isinstance(visible, bool) else None
    m = {k: v for x in d["results"].values() for k, v in x["metrics"].items()}
    if k in ("rec", "stop", "ready") and set(d["checks"]) & {"Sony", "ATEM ISO"}:
        from .telemetry import TTL

        sources = [
            d["results"].get(x) for x in d["checks"] if x in ("Sony", "ATEM ISO")
        ]
        if len(sources) != 1 or not sources[0]:
            return None
        src = sources[0]
        if src["communication"] != "ok" or not 0 <= now - src["stamp"] <= TTL:
            return None
        m = src["metrics"]
        if m.get("recording_pending") == "true":
            return None
    if d.get("stale") and k not in ("age", "reach", "link"):
        return None
    value = r.get("value", "")
    if d["communication"] == "error" and k not in ("reach", "link", "age"):
        return None
    if k == "age":
        if any(
            "Hinweis" in x["metrics"]
            or x["communication"] == "error"
            or x["network"] == "error"
            for x in d["results"].values()
        ):
            return None
        stamps = [x["stamp"] for x in d["results"].values()]
        return now - min(stamps) <= float(value) if stamps and min(stamps) > 0 else None
    if k in ("min", "max"):
        try:
            a = float(m[r["metric"]])
            return a >= float(value) if k == "min" else a <= float(value)
        except (ValueError, TypeError, KeyError):
            return None
    if k in ("hdmi", "source"):
        sources = [
            str(m.get(x, "")).casefold()
            for x in (["source_name", "source_id"] if k == "hdmi" else ["source"])
        ]
        return (
            value.casefold() in sources
            if any(x not in ("", "unknown", "none") for x in sources)
            else None
        )
    if (
        k in ("on", "off", "rec", "stop", "running", "demand")
        or k == "ready"
        and "rec" in capabilities(d)[0]
    ):
        field, expected = {
            "on": ("power", "on"),
            "off": ("power", "off"),
            "rec": ("recording", "true"),
            "stop": ("recording", "false"),
            "ready": ("recording_available", "true"),
            "running": ("running", "true"),
            "demand": ("running", "true"),
        }[k]
        v = m.get(field)
        return (
            v == expected
            if v in (("on", "off") if field == "power" else ("true", "false"))
            else None
        )
    field = {
        "reach": "network",
        "link": "communication",
        "ready": "operation",
        "input": "signal",
        "output": "signal",
    }.get(k)
    return {"ok": True, "error": False, "warning": False}.get(d.get(field))


def timecode_status(d, o, now):
    """Classify a dedicated signal without inferring the source device's health."""
    if d["kind"] != "Timecode-Signal" or d["checks"] not in (
        ["MIDI-Timecode"], ["ArtTimeCode"]
    ):
        return
    if d["status"] in ("maintenance", "unconfigured", "stale", "error", "warning"):
        return
    result = d["results"].get(d["checks"][0])
    if not result:
        return
    metrics = result["metrics"]
    rules, _ = resolve(d, phase(o), o["plan"], False)
    expected = any(
        r["key"] in ("running", "link") or (r["key"] == "demand" and o["demand"])
        for r in rules
    )
    if metrics.get("lost"):
        if expected:
            d.update(status="error", signal="error", timecodeLabel="Signalverlust")
        else:
            d.update(status="unknown", timecodeLabel="Kein Empfang")
        return
    received = metrics.get("received")
    if (
        result["communication"] != "ok" or result["signal"] != "ok"
        or not isinstance(received, (float, int))
        or not -1 < now - received < 1
        or "Hinweis" in metrics
    ):
        return
    if metrics.get("running") == "true":
        d.update(status="ok", timecodeLabel="Läuft")
    elif metrics.get("running") == "false":
        d.update(status="warning", timecodeLabel="Stillstand")


def evaluate(d, p, plan, now, pre=False, demand=False):
    rules, origin = resolve(d, p, plan, pre)
    required = [
        r for r in rules if r["key"] != "optional" and (r["key"] != "demand" or demand)
    ]
    level = p["level"]
    failed = []
    unknown = []
    levels = []
    if d["maintenance"]:
        state = "Wartung"
    elif d["status"] == "unconfigured":
        state = "Nicht konfiguriert"
    elif not required:
        state = "Keine Anforderung"
    elif d["blocked"] or d["outage"]:
        state = "Folgefehler"
    elif d["stale"]:
        state = "Veraltet"
    else:
        for r in required:
            verdict = measure(d, r, now)
            if verdict is not True:
                (unknown if verdict is None else failed).append(
                    LABELS[r["key"]] + " " + r.get("metric", "")
                )
                levels.append(r.get("severity") or level)
        state = (
            "Nicht erfüllt" if failed else "Nicht überprüfbar" if unknown else "Erfüllt"
        )
    if levels:
        level = max(levels, key=LEVELS.index)
    return dict(
        state=state,
        level=level,
        rules=rules,
        origin=origin,
        required=bool(required),
        detail=", ".join(failed + unknown),
    )


def alarm(db, d, p, o, now, pending):
    a = d["assessment"]
    technical = d["status"] in ("error", "warning")
    if d.get("timecodeLabel") == "Stillstand":
        # A held frame only violates a rule when progress is required.
        technical = False
    problem = a["state"] in (
        "Nicht erfüllt",
        "Veraltet",
        "Nicht überprüfbar",
        "Folgefehler",
    )
    if d["status"] == "unknown" and not d.get("checked") and "checked" in d:
        return
    level = None
    if problem or technical:
        level = a["level"]
        if (
            a["state"] in ("Keine Anforderung", "Folgefehler")
            or d["blocked"]
            or d["outage"]
        ):
            level = "info"
        if (
            a["state"] == "Erfüllt"
            and d["status"] == "warning"
            and not d["blocked"]
            and not d["outage"]
        ):
            level = "info" if any(r["key"] == "off" for r in a["rules"]) else "warning"
    reason = a["detail"] or (a["state"] if problem else "Technischer Zustand")
    if technical and not problem:
        reason = next(
            (
                title
                for k, title in zip(
                    ["network", "communication", "operation", "signal"],
                    ["Netzwerk", "Kommunikation", "Betrieb", "Signal"],
                )
                if d.get(k) == d["status"]
            ),
            reason,
        )
    if problem and a["state"] != "Folgefehler" and d.get("timecodeLabel") in ("Signalverlust", "Stillstand"):
        reason = "Timecode · " + d["timecodeLabel"]
    key = d["id"]
    row = db.execute(
        "SELECT * FROM incidents WHERE device=? AND end IS NULL", (key,)
    ).fetchone()
    if level == "info" and not p.get("logInfo", True):
        level = None
    if (
        row
        and level == "error"
        and p.get("escalate")
        and row["reason"] == reason
        and (
            row["level"] == "critical"
            or (not row["ack"] and now - row["start"] >= p["escalate"])
        )
    ):
        if row["level"] == "error":
            db.execute("UPDATE incidents SET level='critical' WHERE id=?", (row["id"],))
        return
    if (
        row
        and row["level"] == level
        and row["reason"] == reason
        or not row
        and not level
    ):
        pending.pop(key, None)
        return
    target = (level, reason if level else "", p["id"])
    if pending.get(key, (None,))[0] != target:
        pending[key] = (target, now)
    if now - pending[key][1] < (p["delay"] if level else p["recovery"]):
        return
    if level and now - o["since"] < p["grace"]:
        return
    pending.pop(key, None)
    if row:
        db.execute(
            "UPDATE incidents SET end=?,closure=? WHERE id=?",
            (now, "Bewertung geändert" if level else "Erholt", row["id"]),
        )
    if level:
        db.execute(
            "INSERT INTO incidents(production,device,name,level,reason,start,phase) VALUES(?,?,?,?,?,?,?)",
            (d["production"], key, d["name"], level, reason, now, p["name"]),
        )


def phase(o, key=None):
    return next(
        (p for p in o["plan"]["phases"] if p["id"] == (key or o["active"])), None
    )


def enrich(db, items, now):
    ops = {row[0]: load(db, row[0]) for row in db.execute("SELECT pid FROM operations")}
    demo = {
        row[0]
        for row in db.execute(
            "SELECT id FROM productions WHERE demo=1 AND mode='active'"
        )
    }
    for d in items:
        o = ops[d["production"]]
        if d["production"] in demo:
            simulate(d, o["scene"])
        timecode_status(d, o, now)
        d["capabilities"], d["metrics"] = capabilities(d)
        d["assessment"] = evaluate(d, phase(o), o["plan"], now, demand=o["demand"])
    return ops


def validate_plan(plan, active):
    import math

    ids = {p.id for p in plan.phases}
    if (
        len(ids) != len(plan.phases)
        or active not in ids
        or plan.start not in ids
        or len({p.name for p in plan.phases}) != len(ids)
    ):
        return False
    if len(set(t.id for t in plan.tasks)) != len(plan.tasks) or any(
        set(t.targets) - ids for t in plan.tasks
    ):
        return False
    for group in [plan.general] + [p.rules for p in plan.phases]:
        for rules in group.values():
            for r in rules:
                if r.key not in LABELS:
                    return False
                if r.key in ("min", "max", "age"):
                    try:
                        if (
                            not math.isfinite(float(r.value))
                            or r.key == "age"
                            and float(r.value) < 0
                        ):
                            return False
                    except ValueError:
                        return False
                if r.key in ("min", "max") and not r.metric:
                    return False
                if r.key in ("source", "hdmi") and not r.value:
                    return False
    return True


def describe(db, o, items, now):
    pid = o["pid"]
    o["changes"] = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM transitions WHERE pid=? ORDER BY id DESC", (pid,)
        )
    ]
    o["history"] = [
        dict(r)
        for r in db.execute(
            "SELECT id,version,started,finished,json_extract(data,'$.target.name') target,json_extract(data,'$.summary') summary FROM runs WHERE pid=? ORDER BY id DESC",
            (pid,),
        )
    ]
    phases = o["plan"]["phases"]
    nxt = phases[(phases.index(phase(o)) + 1) % len(phases)]
    o["next"] = nxt["id"]
    o["missing"] = sum(
        evaluate(d, nxt, o["plan"], now, True, o["demand"])["state"]
        not in ("Erfüllt", "Keine Anforderung", "Wartung")
        for d in items
    )
    o["manual"] = sum(nxt["id"] in t["targets"] for t in o["plan"]["tasks"])
    latest = next((r for r in o["history"] if not r["finished"]), None)
    if latest:
        tasks = json.loads(
            db.execute("SELECT data FROM runs WHERE id=?", (latest["id"],)).fetchone()[
                0
            ]
        )["manual"]
        o["openManual"] = sum(t["status"] == "Offen" for t in tasks)
    else:
        o["openManual"] = 0
    for d in items:
        d["previews"] = [resolve(d, p, o["plan"], True) for p in phases]
    o["matrix"] = {
        d["id"]: [resolve(d, p, o["plan"], False) for p in phases] for d in items
    }


def capture(d, p, o, now, pre=True):
    return dict(
        id=d["id"],
        name=d["name"],
        trade=d["trade"],
        status=d["status"],
        assessment=evaluate(d, p, o["plan"], now, pre, o["demand"]),
        results=d["results"],
        blocked=d["blocked"],
        at=now,
    )


def summary(data):
    bad = sum(
        x["assessment"]["state"] not in ("Erfüllt", "Keine Anforderung", "Wartung")
        for x in data["auto"]
    )
    bad += sum(
        t["status"] in ("Offen", "Fehlgeschlagen", "Übersprungen")
        for t in data["manual"]
    )
    return f"{bad} ungeklärt" if bad else "Ohne Abweichung"
