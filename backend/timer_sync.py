"""Read local Show-Timer displays. Absence alone never proves deletion."""
import json
import os
import time
from pathlib import Path

import httpx
from fastapi import HTTPException

from . import autosetup
from .deck_sync import referenced
from .inventory import Device


def removed_ids(port):
    support = Path.home() / "Library/Application Support"
    if port != 8088 or os.getenv("STAGEWATCH_DB") != str(support / "StageWatch/stagewatch.sqlite"):
        return set()
    path = support / "Show Timer/session.displays.json"
    try:
        if path.is_symlink() or path.stat().st_size > 8_000_000:
            return set()
        removed = json.loads(path.read_bytes()).get("removed")
        if isinstance(removed, list) and all(isinstance(x, str) for x in removed):
            return set(removed)
    except (OSError, ValueError, AttributeError):
        pass
    return set()


async def read(port):
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=3) as client:
        response = await client.get(f"http://127.0.0.1:{port}/api/state")
        response.raise_for_status()
        return response.json()["devices"]


def displays(rows):
    if not isinstance(rows, list) or len(rows) > 256:
        raise ValueError()
    result = {}
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if (not isinstance(key, str) or not 1 <= len(key) <= 100 or key in result
                or key.strip() != key or not key.isprintable()
                or type(row.get("online")) is not bool
                or not isinstance(row.get("name"), str)
                or not isinstance(row.get("platform"), str)):
            raise ValueError()
        name = " ".join(row["name"].split())
        result[key] = (name or f"{row['platform'].strip() or 'Display'} · {key[:6].upper()}")[:80]
    return result


def reconcile(db, pid, port, rows):
    config, items, _ = autosetup.snapshot(db, pid)
    if not port or config["timer_port"] != port:
        raise HTTPException(409, "Show-Timer-Port geändert")
    current = displays(rows)
    section = f"timerSync:{port}"
    saved = db.execute("SELECT value FROM preferences WHERE pid=? AND section=?",
                       (pid, section)).fetchone()
    owned = json.loads(saved[0]) if saved else {}
    before = json.dumps(owned)
    reserved = referenced(db, pid, config, items)
    removed = removed_ids(port) - current.keys()
    linked = {d["instance"] for d in items.values() if "Timer-Client" in d["checks"]}
    servers = [i for i, d in items.items() if "Show-Timer" in d["checks"]]
    added, deleted, renamed = [], [], []
    with db:
        for key, entry in list(owned.items()):
            i = entry["id"]
            if items.get(i) != entry["config"]:
                del owned[key]
            elif key in removed and i not in reserved:
                db.execute("DELETE FROM devices WHERE id=?", (i,))
                db.execute("UPDATE incidents SET end=?,closure='Show-Timer' WHERE device=? AND end IS NULL",
                           (int(time.time()), i))
                deleted.append(i)
                del owned[key]
            elif key in current and entry["config"]["name"] != current[key]:
                entry["config"]["name"] = current[key]
                db.execute("UPDATE devices SET config=? WHERE id=?", (json.dumps(entry["config"]), i))
                renamed.append(i)
        for key, name in current.items():
            if key in linked:
                continue
            device = Device(name=name, production=pid, trade="Show-Timer-Clients",
                            kind="Anwendungsclient", checks=["Timer-Client"], instance=key,
                            dependencies=servers if len(servers) == 1 else [])
            i = db.execute("INSERT INTO devices(config) VALUES(?)",
                           (device.model_dump_json(),)).lastrowid
            owned[key] = dict(id=i, config=device.model_dump(mode="json"))
            added.append(i)
        if json.dumps(owned) != before:
            db.execute("INSERT OR REPLACE INTO preferences(pid,section,value) VALUES(?,?,?)",
                       (pid, section, json.dumps(owned)))
        if added or deleted or renamed:
            db.execute("INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
                       (int(time.time()), pid, f"Displays +{added} −{deleted} umbenannt {renamed}", "Show-Timer"))
    return added, deleted, renamed
