"""Short, receive-only discovery. Do not share occupied ports or change routing."""
import asyncio
import json
import os
import socket
import sys
import time
from ipaddress import IPv4Address

from . import discovery, show
from .inventory import Device


def receive_art(tracks, packet, sender, local):
    if len(packet) != 19:
        return
    stream = packet[13]
    tc = show.art(packet, stream)
    key = show.ART, sender, local, 6454, stream
    if not tc or (key not in tracks and len(tracks) >= 64):
        return
    if key not in tracks:
        tracks[key] = show.Track()
    try:
        tracks[key].update(tc, time.time())
    except ValueError:
        pass


def broadcast_addresses(nets):
    return {str(net.broadcast_address) for net in nets if net.prefixlen < 31}


def listen(ips, loop, tracks, notes):
    sockets = []
    reserved = {key[2] for key in show._receivers if key[0] == show.ART}

    def receive(sock, local):
        for _ in range(32):
            try:
                packet, addr = sock.recvfrom(20)
            except OSError:
                return
            receive_art(tracks, packet, addr[0], local)

    for ip in sorted(ips)[:16]:
        if ip in reserved or IPv4Address(ip).is_unspecified or IPv4Address(ip).is_multicast:
            continue
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setblocking(False)
            sock.bind((ip, 6454))
            loop.add_reader(sock.fileno(), receive, sock, ip)
            sockets.append(sock)
        except OSError:
            sock.close()
            notes.append(f"{ip} · UDP 6454 nicht verfügbar")
    return sockets


async def midi_sources():
    proc = await show.helper("list")
    try:
        return json.loads(await asyncio.wait_for(proc.stdout.readline(), 2))
    finally:
        await show.stop(proc)


async def discover(kinds):
    if sys.platform != "darwin" or os.getenv("STAGEWATCH_DISABLE_DISCOVERY") == "1":
        return [], []
    notes, temporary, names = [], [], {}
    tracks = {k: v.track for k, v in show._receivers.items() if k[0] in kinds and k[0] == show.MTC}
    observers = []

    def observe(packet, sender, local):
        receive_art(tracks, packet, sender, local)

    if show.MTC in kinds:
        try:
            rows = await midi_sources()
            for row in rows[:12]:
                names[int(row["uid"])] = row["name"]
            if len(rows) > 12:
                notes.append("Mehr als zwölf MIDI-Quellen · manuell auswählen")
                names.clear()
        except (OSError, ValueError, TimeoutError, KeyError, TypeError):
            notes.append("MIDI-Quellen nicht verfügbar")
    loop = asyncio.get_running_loop()
    sockets = []
    if show.ART in kinds:
        nets, ips = await asyncio.to_thread(discovery.interfaces)
        sockets = listen(ips | broadcast_addresses(nets), loop, tracks, notes)
        # Discover other senders and streams on occupied StageWatch sockets
        # without ever feeding mismatched packets into the live timecode.
        for receiver in show._receivers.values():
            if receiver.name == show.ART:
                receiver.observers.add(observe)
                observers.append(receiver)
    try:
        for uid in names:
            key = show.MTC, None, None, None, uid
            if key not in tracks:
                obj = show.Receiver(key)
                temporary.append(obj)
                tracks[key] = obj.track
        await asyncio.sleep(2.5)
        found = []
        for key, track in tracks.items():
            kind, host, local, _, source = key
            info = track.snapshot(kind, time.time())["metrics"]
            if info.get("running") != "true":
                continue
            label = (names.get(source, str(source)) if kind == show.MTC
                     else f"{host} → {local} · Stream {source}")
            found.append(dict(kind=kind, host=host, local=local, source=str(source),
                              label=label, timecode=info["timecode"], fps=info["fps"]))
        for kind in sorted(kinds):
            if not any(x["kind"] == kind for x in found):
                notes.append(f"{kind} · kein laufendes Signal")
        return found, notes
    finally:
        for receiver in observers:
            receiver.observers.discard(observe)
        for sock in sockets:
            loop.remove_reader(sock.fileno())
            sock.close()
        for obj in temporary:
            obj.close()
        await asyncio.gather(*(obj.task for obj in temporary), return_exceptions=True)


def candidates(items, kind):
    return [(i, d) for i, d in items.items() if d["kind"] == "Timecode-Signal"
            and (kind in d["checks"] or (not d["checks"] and
                 d["name"].startswith("MIDI-Timecode" if kind == show.MTC else "Art-Net-Timecode")))]


async def assign(items, changes, report):
    kinds = {k for k in (show.MTC, show.ART) if candidates(items, k)}
    if not kinds:
        return
    found, notes = await discover(kinds)
    report["notes"].extend(notes)
    for x in found:
        report["notes"].append(f'{x["kind"]} · {x["label"]} · {x["timecode"]}')
    for kind in kinds:
        targets = candidates(items, kind)
        hits = [x for x in found if x["kind"] == kind]
        if len(hits) != 1 or len(targets) != 1:
            continue
        i, raw = targets[0]
        d = Device.model_validate(raw)
        x = hits[0]
        if d.maintenance or i in changes or d.checks not in ([], [kind]):
            continue
        if kind == show.MTC:
            if d.options.get("midi_uid"):
                continue
            d.options["midi_uid"] = x["source"]
        else:
            if d.host or d.options.get("listen_ip") or d.options.get("art_stream"):
                continue
            d.host = IPv4Address(x["host"])
            d.options.update(listen_ip=x["local"], art_stream=x["source"])
        d.checks = [kind]
        changes[i] = d
        next(r for r in report["rows"] if r["id"] == i).update(
            group="ready", changed=True, detail=f'{kind} · {x["label"]}'
        )
