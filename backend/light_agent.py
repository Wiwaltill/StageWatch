"""Receive-only StageWatch Agent on a trusted private lighting VLAN."""
import asyncio
import ipaddress
import re
import socket
import time

CHECKS = ["Agent · grandMA3", "Agent · DMX-Key"]
PORT = 9031
listeners = {}
requested = {}
retry = {}


def endpoint(d):
    host = ipaddress.IPv4Address(d["host"])
    local = ipaddress.IPv4Address(d["options"]["listen_ip"])
    for ip in (host, local):
        if not any(ip in ipaddress.ip_network(net) for net in
                   ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            raise ValueError
    if local == host:
        raise ValueError
    return str(local), str(host)


class Listener:
    def __init__(self, local):
        self.allowed = set()
        self.latest = {}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.setblocking(False)
            self.sock.bind((local, PORT))
            asyncio.get_running_loop().add_reader(self.sock, self.receive)
        except Exception:
            self.sock.close()
            raise

    def close(self):
        asyncio.get_running_loop().remove_reader(self.sock)
        self.sock.close()

    def receive(self):
        for _ in range(32):
            try:
                payload, (ip, _) = self.sock.recvfrom(64)
            except OSError:
                break
            self.accept(ip, payload)

    def accept(self, ip, payload):
        if ip in self.allowed and re.fullmatch(rb"SWA1:[01?]:[01?](?::(?:30|60))?", payload):
            self.latest[ip] = time.monotonic(), payload.decode().split(":")[1:]


def bind(local):
    if local in listeners or local not in requested or len(listeners) >= 8:
        return
    if time.monotonic() < retry.get(local, 0):
        return
    try:
        listeners[local] = Listener(local)
        listeners[local].allowed = requested[local]
    except OSError:
        retry[local] = time.monotonic() + 5


def reconcile(items):
    wanted = {}
    for d in items:
        if d.get("maintenance") or "Demo" in d["checks"] or not set(CHECKS).intersection(d["checks"]):
            continue
        try:
            local, host = endpoint(d)
        except (ValueError, KeyError, TypeError):
            continue
        wanted.setdefault(local, set()).add(host)
    requested.clear()
    requested.update(wanted)
    retry.clear()
    for local in listeners.keys() - wanted.keys():
        listeners.pop(local).close()
    for local, allowed in wanted.items():
        bind(local)
        if local not in listeners:
            continue
        receiver = listeners[local]
        receiver.allowed = allowed
        for ip in receiver.latest.keys() - allowed:
            del receiver.latest[ip]


async def probe(name, d, c, batch):
    from .telemetry import sample

    try:
        local, host = endpoint(d)
    except (ValueError, KeyError, TypeError):
        return sample(Hinweis="Zwei unterschiedliche private IPv4-Adressen erforderlich")
    bind(local)
    receiver = listeners.get(local)
    if not receiver:
        return sample(Hinweis="Lokale IP und UDP-Port 9031 prüfen")
    entry = receiver.latest.get(host)
    timeout = int(entry[1][2]) + 7 if entry and len(entry[1]) == 3 else 7
    if not entry or not 0 <= time.monotonic() - entry[0] < timeout:
        return sample(Hinweis="Kein aktuelles Agentensignal")
    index = CHECKS.index(name)
    value = entry[1][index]
    if value == "?":
        return sample("ok", "ok", Hinweis="Auswahl und Erkennung im Agenten prüfen")
    ok = value == "1"
    labels = ("Läuft", "Nicht gestartet") if index == 0 else ("USB verbunden", "USB getrennt")
    return sample("ok", "ok", "ok" if ok else "error", Agent=labels[0 if ok else 1])
