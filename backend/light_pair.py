"""Authenticated address discovery for an explicitly paired, linked lighting Mac."""

import asyncio
import hmac
from ipaddress import IPv4Address
import json
import logging
import os
import re
import secrets
import socket
import time

from fastapi import HTTPException, Request

from . import access, discovery, light_agent, surfaces

PORT = 9032
PREFIX = "lightPair:"


def credential_id(db, pid, parent):
    row = db.execute("SELECT value FROM preferences WHERE pid=? AND section=?",
                     (pid, PREFIX + str(parent))).fetchone()
    return "lighting:" + row[0] if row else None


def install(app):
    @app.post("/api/light-pair/{parent}/{action}")
    async def pairing(parent: int, action: str, request: Request):
        if not access.loopback(request) or request.state.role != "admin":
            raise HTTPException(403, "Nur am Haupt-Mac als Administrator.")
        db = app.state.db
        row = db.execute("SELECT config FROM devices WHERE id=?", (parent,)).fetchone()
        if not row or action not in ("code", "remove"):
            raise HTTPException(404, "Licht-Mac fehlt.")
        d = json.loads(row[0])
        pid = d["production"]
        if not db.execute("SELECT 1 FROM productions WHERE id=? AND demo=0", (pid,)).fetchone():
            raise HTTPException(409, "Reale Produktion erforderlich.")
        origin = credential_id(db, pid, parent)
        section = PREFIX + str(parent)
        if action == "remove":
            if origin:
                surfaces.save_credential(origin, "")
                with db:
                    db.execute("DELETE FROM preferences WHERE pid=? AND section=?", (pid, section))
            return {"removed": True}
        if d["kind"] != "Rechner" or d["options"].get("lightAgent") != "1":
            raise HTTPException(409, "Zuerst die Verknüpfung speichern.")
        if not origin:
            identifier = secrets.token_hex(16)
            origin = "lighting:" + identifier
            with db:
                db.execute("INSERT INTO preferences VALUES(?,?,?)", (pid, section, identifier))
        code = surfaces.credential(origin)
        if not code:
            code = secrets.token_hex(16)
            surfaces.save_credential(origin, code)
        return {"code": code}


def signed(code, text):
    payload = text.encode("ascii")
    return payload + b":" + hmac.digest(bytes.fromhex(code), payload, "sha256").hex().encode()


def verify(code, challenge, peer, payload):
    fields = payload.split(b":")
    if len(fields) != 6 or not re.fullmatch(rb"[0-9a-f]{32}", fields[4]):
        return None
    body = f"{challenge}:{peer}:{fields[4].decode()}"
    if hmac.compare_digest(payload, signed(code, "SWA6:" + body)):
        return signed(code, "SWC6:" + body)
    return None


def group(db, pid, parent):
    items = {i: json.loads(raw) for i, raw in db.execute(
        "SELECT id,config FROM devices WHERE json_extract(config,'$.production')=?", (pid,))}
    d = items.get(parent)
    if not d or d["kind"] != "Rechner" or d["options"].get("lightAgent") != "1" or d["maintenance"]:
        return None
    children = {i: c for i, c in items.items() if c["dependencies"] == [parent]
                and set(c["checks"]).intersection(light_agent.CHECKS)}
    if (len(children) != 2 or not any(not c["maintenance"] for c in children.values())
            or sorted(c["checks"] for c in children.values()) != sorted([n] for n in light_agent.CHECKS)):
        return None
    try:
        local, peer = light_agent.endpoint(d)
        if any(light_agent.endpoint(c) != (local, peer) for c in children.values()):
            return None
    except (ValueError, KeyError, TypeError):
        return None
    return local, peer, {parent: d, **children}


def enabled(db):
    return [(pid, int(section[len(PREFIX):]), "lighting:" + key)
            for pid, section, key in db.execute(
                "SELECT pid,section,value FROM preferences JOIN productions ON id=pid "
                "WHERE mode='active' AND demo=0 AND section LIKE 'lightPair:%'")
            if section[len(PREFIX):].isdigit()]


def move(db, pid, members, previous, peer):
    if peer == previous:
        return True
    if db.execute("SELECT 1 FROM devices WHERE json_extract(config,'$.production')=? "
                  "AND json_extract(config,'$.host')=?", (pid, peer)).fetchone():
        return False
    now = int(time.time())
    with db:
        for i, device in members.items():
            db.execute("UPDATE devices SET config=json_set(config,'$.host',?) WHERE id=?", (peer, i))
        db.execute(
            "INSERT INTO incidents(production,device,name,level,reason,start,end,phase,closure) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (pid, 0, "Licht-Mac", "info", f"IPv4 · {previous} → {peer}", now, now,
             "System", "Agent bestätigt"),
        )
    return True


async def probe(state, changed, binding, search):
    db = state.db
    pid, parent, origin = binding
    current = group(db, pid, parent)
    code = surfaces.credential(origin)
    if not current or not re.fullmatch("[0-9a-f]{32}", code):
        return False
    local, previous, members = current
    nets, own = await asyncio.to_thread(discovery.interfaces)
    matches = [net for net, names in nets.items() if IPv4Address(local) in net and len(names) == 1]
    if local not in own or len(matches) != 1 or matches[0].prefixlen > 30:
        return False
    net = matches[0]
    target = str(net.broadcast_address) if search else previous
    if not search and not discovery.local(previous, {net: nets[net]}, own):
        return False
    challenge = f"{local}:{secrets.token_hex(16)}"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind((local, 0))
        sock.sendto(signed(code, "SWD6:" + challenge), (target, PORT))
        # Agent samples its socket every two seconds. Reject ambiguous responses.
        await asyncio.sleep(3)
        replies = {}
        for _ in range(64):
            try:
                payload, (peer, port) = sock.recvfrom(256)
            except BlockingIOError:
                break
            if (port != PORT or (not search and peer != previous)
                    or not discovery.local(peer, {net: nets[net]}, own)):
                continue
            ack = verify(code, challenge, peer, payload)
            if ack:
                replies[peer] = ack
        if (len(replies) != 1 or state.db is not db or binding not in enabled(db)
                or group(db, pid, parent) != current or surfaces.credential(origin) != code):
            return False
        peer, ack = replies.popitem()
        if not move(db, pid, members, previous, peer):
            return False
        if previous != peer:
            for i in members:
                state.values.pop(i, None)
                state.pending.pop(i, None)
            changed()
        sock.sendto(ack, (peer, PORT))
        return True


async def monitor(state, changed):
    if os.getenv("STAGEWATCH_DISABLE_DISCOVERY") == "1":
        return
    missed = set()
    while True:
        try:
            bindings = enabled(state.db)
            missed.intersection_update(bindings)
            if bindings:
                results = await asyncio.gather(
                    *(probe(state, changed, b, b in missed) for b in bindings),
                    return_exceptions=True)
                missed = {b for b, result in zip(bindings, results) if result is not True}
        except Exception:
            logging.exception("Licht-Mac-Zuordnung fehlgeschlagen")
        await asyncio.sleep(2)
