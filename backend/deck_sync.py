"""Mirror every Companion surface by ID, regardless of type or connection."""
import json
import re
import time

from fastapi import HTTPException

from . import autosetup, widgets, dock_links
from .inventory import Device, parents


def validated_surfaces(rows):
    seen = set()
    result = []
    for row in rows:
        key = row.get("id")
        if (not isinstance(key, str) or not 1 <= len(key) <= 100
                or key != key.strip() or key in ("", ".", "..") or key in seen
                or not key.isprintable() or type(row.get("isConnected")) is not bool):
            raise HTTPException(409, "Unvollständige oder doppelte Surface-Daten")
        seen.add(key)
        result.append(row)
    return result


def referenced(db, pid, config, items):
    ids = {i for d in items.values() for i in parents(d)}
    ids.update(n["anchor"] for n in config["networks"])
    ids.update(int(k) for k in config["layout"] if k.isdecimal())
    plan = json.loads(db.execute("SELECT plan FROM operations WHERE pid=?", (pid,)).fetchone()[0])
    for phase in plan["phases"]:
        for scope in phase.get("rules", {}):
            match = re.fullmatch(r"(?:pre:)?d:(\d+)", scope)
            if match:
                ids.add(int(match[1]))
    for layout in widgets.read(db, pid).settings.layouts:
        for widget in layout.widgets:
            if widget.kind in ("Gerät", "Messwert"):
                ids.add(int(widget.target.partition(":")[0]))
    return ids


def reconcile(db, pid, origin, rows, *, periodic=False, locations=None, relinked=None):
    """Only records created here and still unchanged are eligible for removal."""
    config, items, _ = autosetup.snapshot(db, pid)
    if origin != f"http://{config['companion']}:{config['companion_port']}":
        raise HTTPException(409, "Companion-Adresse geändert")
    pool = validated_surfaces(rows)
    section = "deckSync:" + origin
    saved = db.execute("SELECT value FROM preferences WHERE pid=? AND section=?",
                       (pid, section)).fetchone()
    owned = json.loads(saved[0]) if saved else {}
    before = json.dumps(owned)
    reserved = referenced(db, pid, config, items)
    present = {row["id"] for row in rows}
    linked = {d["instance"] for d in items.values() if "Oberfläche" in d["checks"]}
    names = {d["name"].casefold() for d in items.values()}
    added, removed = [], []
    with db:
        for key, entry in list(owned.items()):
            i = entry["id"]
            if items.get(i) != entry["config"]:
                del owned[key]
            elif key in present or i in reserved:
                entry["missing"] = False
            elif periodic:
                if not entry["missing"]:
                    entry["missing"] = True
                    continue
                db.execute("DELETE FROM devices WHERE id=?", (i,))
                db.execute("UPDATE incidents SET end=?,closure='Companion' WHERE device=? AND end IS NULL",
                           (int(time.time()), i))
                items.pop(i)
                removed.append(i)
                del owned[key]
        for row in pool:
            key = row["id"]
            if key in linked:
                continue
            label = next((v.strip() for v in (row.get("type"), row.get("name"), row.get("displayName"))
                          if isinstance(v, str) and v.strip()), "Surface " + key[-6:])
            base = " ".join(re.sub(r"^Elgato\s+", "", label, flags=re.I).split())[:70]
            name = base
            index = 1
            while name.casefold() in names:
                index += 1
                name = f"{base} · {index}"
            names.add(name.casefold())
            device = Device(name=name, production=pid, trade="Bedienoberflächen",
                            kind="Companion-Oberfläche", checks=["Oberfläche"], instance=key)
            i = db.execute("INSERT INTO devices(config) VALUES(?)",
                           (device.model_dump_json(),)).lastrowid
            owned[key] = dict(id=i, config=device.model_dump(mode="json"), missing=False)
            items[i] = device.model_dump(mode="json")
            added.append(i)
        for i, deps in dock_links.links(items, rows, locations or {}):
            d = items[i]
            d["dependencies"] = deps
            entry = owned.get(d["instance"])
            if entry and entry["id"] == i:
                entry["config"]["dependencies"] = deps
            db.execute("UPDATE devices SET config=? WHERE id=?", (json.dumps(d), i))
            db.execute("INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
                       (int(time.time()), pid, f"Dock-Abgleich {i} → {deps}", "Companion"))
            if relinked is not None:
                relinked.append(i)
        if json.dumps(owned) != before:
            db.execute("INSERT OR REPLACE INTO preferences(pid,section,value) VALUES(?,?,?)",
                       (pid, section, json.dumps(owned)))
        if added or removed:
            db.execute("INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
                       (int(time.time()), pid, f"Surfaces +{added} −{removed}", "Companion"))
    return added, removed
