"""Follow confirmed local IPv4 references, never search/replace arbitrary strings."""

import asyncio
import hashlib
from ipaddress import IPv4Address
import json
import logging
import re
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass

from .inventory import Device, Settings

SECTION = "localIPv4"


@dataclass(frozen=True)
class Link:
    identity: str
    name: str
    ip: str
    broadcast: str
    tag: int | None = None


def parse(output):
    blocks = dict(re.findall(r"^([a-z]+\d+): flags=([^\n]*(?:\n[ \t]+[^\n]*)*)", output, re.M))

    def identity(name):
        if re.fullmatch(r"bond\d+", name):
            return name  # the MAC may change when the primary member leaves
        mac = re.search(r"\bether ([0-9a-f:]{17})\b", blocks.get(name, ""))
        if re.fullmatch(r"en\d+", name) and mac and mac[1] != "00:00:00:00:00:00":
            return hashlib.sha256(mac[1].encode()).hexdigest()
        return ""

    links = []
    for name, block in blocks.items():
        if "status: active" not in block:
            continue
        tag = None
        key = identity(name)
        vlan = re.search(r"vlan: (\d+) parent interface: (\w+)", block)
        if vlan:
            tag = int(vlan[1])
            parent = identity(vlan[2])
            key = f"{parent}/vlan/{tag}" if parent else ""
        if not key:
            continue
        for ip, broadcast in re.findall(
            r"\binet ([\d.]+) netmask \w+(?: broadcast ([\d.]+))?", block
        ):
            addr = IPv4Address(ip)
            if not (addr.is_loopback or addr.is_link_local or addr.is_multicast
                    or addr.is_unspecified or addr.is_reserved):
                links.append(Link(key, name, ip, broadcast, tag))
    return links


def read():
    return parse(subprocess.check_output(
        ["/sbin/ifconfig", "-a"], text=True, timeout=1, stderr=subprocess.DEVNULL
    ))


def reconcile(db, links):
    """Call in one transaction. Keep a binding through disconnects and restarts."""
    counts = Counter(link.identity for link in links)
    unique = {link.identity: link for link in links if counts[link.identity] == 1}
    owners = Counter(x for link in links for x in (link.ip, link.broadcast) if x)
    affected = set()
    for pid, raw in db.execute("SELECT id,settings FROM productions WHERE demo=0 AND mode='active'"):
        saved = db.execute("SELECT value FROM preferences WHERE pid=? AND section=?",
                           (pid, SECTION)).fetchone()
        old = json.loads(saved[0]) if saved else {}
        bindings = {}
        changes = set()

        def follow(field, value, *, broadcast=False, network=None):
            if not value or value == "255.255.255.255":
                return value
            binding = old.get(field)
            if not binding or binding["value"] != value:
                if owners[value] != 1:
                    return value
                for link in unique.values():
                    if link.ip == value or (broadcast and link.broadcast == value):
                        binding = dict(key=link.identity, value=value,
                                       broadcast=link.ip != value)
                        break
                else:
                    return value
            if binding["broadcast"] and not broadcast:
                return value
            bindings[field] = binding
            link = unique.get(binding["key"])
            if not link:
                return value
            if network and (network.get("interface") not in ("", None, link.name)
                            or network.get("vlan") not in (None, link.tag)):
                return value
            target = link.broadcast if binding["broadcast"] else link.ip
            if not target or target == value or owners[target] != 1 or owners[value]:
                return value
            changes.add((link.name, value, target))
            binding["value"] = target
            return target

        settings = json.loads(raw)
        before = json.dumps(settings)
        if settings.get("companion"):
            settings["companion"] = follow("companion", settings["companion"])
        for net in settings.get("networks", []):
            if net.get("local_ip"):
                net["local_ip"] = follow("network:" + net["name"], net["local_ip"], network=net)
        settings_changed = before != json.dumps(settings)
        if settings_changed:
            Settings.model_validate(settings)
            db.execute("UPDATE productions SET settings=? WHERE id=?", (json.dumps(settings), pid))
        for did, config in db.execute(
            "SELECT id,config FROM devices WHERE json_extract(config,'$.production')=?", (pid,)
        ).fetchall():
            d = json.loads(config)
            opts = d.get("options", {})
            before = json.dumps(d)
            if opts.get("listen_ip"):
                opts["listen_ip"] = follow(f"{did}:listen", opts["listen_ip"],
                                           broadcast="ArtTimeCode" in d["checks"])
            if d.get("host") and not opts.get("discoveryMac") and (
                (d.get("kind") == "Lokale Anwendung" and not any(
                    check.startswith("Agent · ") for check in d["checks"]
                )) or "ArtTimeCode" in d["checks"]
                or "grandMA3 OSC" in d["checks"] or "QLab OSC" in d["checks"]
                or d.get("name") == "Haupt-MacBook"
            ):
                d["host"] = follow(f"{did}:host", d["host"])
            if before != json.dumps(d):
                Device.model_validate(d)
                db.execute("UPDATE devices SET config=? WHERE id=?", (json.dumps(d), did))
                affected.add(did)
            if settings_changed and (
                set(d["checks"]) & {"Companion", "Modul", "Sony", "Hisense", "Oberfläche"}
                or opts.get("decoderVia") == "companion"
            ):
                affected.add(did)
        if bindings != old or changes:
            db.execute("INSERT OR REPLACE INTO preferences(pid,section,value) VALUES(?,?,?)",
                       (pid, SECTION, json.dumps(bindings)))
        now = int(time.time())
        for name, previous, current in sorted(changes):
            db.execute(
                "INSERT INTO incidents(production,device,name,level,reason,start,end,phase,closure) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (pid, -510, "Mac · " + name, "info", f"IPv4 · {previous} → {current}",
                 now, now, "System", "Lokale Adresse aktualisiert"),
            )
    return affected


async def refresh(state, changed):
    if sys.platform != "darwin":
        return
    try:
        db = state.db
        if not db.execute("SELECT 1 FROM productions WHERE demo=0 AND mode='active' LIMIT 1").fetchone():
            state.address_sample = None
            return
        links = await asyncio.to_thread(read)
        if db is not state.db or (links, state.revision) == state.address_sample:
            return
        with db:
            affected = reconcile(db, links)
        if affected:
            for did in affected:
                state.values.pop(did, None)
                state.pending.pop(did, None)
            changed()
        state.address_sample = links, state.revision
    except Exception:
        logging.exception("Lokaler IPv4-Abgleich fehlgeschlagen")


async def monitor(state, changed):
    if sys.platform != "darwin":
        return
    while True:
        await asyncio.sleep(1)
        await refresh(state, changed)
