"""StageWatch heartbeat and opt-in wake replies on a trusted private lighting VLAN."""
import asyncio
import ipaddress
import json
import re
import socket
import time

from . import ma_monitor, ma_net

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
        self.wanted = {}
        self.channels = {}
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
                payload, (ip, port) = self.sock.recvfrom(1536)
            except OSError:
                break
            self.receive_packet(ip, port, payload)

    def receive_packet(self, ip, port, payload):
        if ip not in self.allowed or len(payload) > 1400:
            return
        header = re.match(rb"SWQ:([A-F0-9]{32}):(on|off|error|unknown):(?=SWA3:)", payload)
        previous = self.latest.get(ip)
        self.accept(ip, payload[header.end():] if header else payload)
        entry = self.latest.get(ip)
        if entry is previous:
            return
        self.channels.pop(ip, None)
        if header and len(entry) == 4 and port >= 1024:
            entry[3]["wake"] = header[2].decode()
            self.channels[ip] = dict(port=port, token=header[1].decode(), seq=0, demand=None)
            self.reply(ip)

    def reply(self, ip):
        entry = self.latest.get(ip)
        channel = self.channels.get(ip)
        if not entry or not channel or ip not in self.allowed or ip not in self.wanted:
            return
        if time.monotonic() - entry[0] >= expiry(entry):
            self.channels.pop(ip, None)
            return
        demand = self.wanted[ip]
        if channel["demand"] != demand:
            channel.update(demand=demand, attempts=0)
        elif channel["attempts"] >= 3 or entry[3]["wake"] == ("on" if demand else "off"):
            return
        channel["seq"] += 1
        channel["attempts"] += 1
        message = f"SWR:{channel['token']}:{channel['seq']}:{int(demand)}"
        try:
            self.sock.sendto(message.encode(), (ip, channel["port"]))
        except OSError:
            pass

    def accept(self, ip, payload):
        if ip not in self.allowed or len(payload) > 1400:
            return
        if payload.startswith((b"SWA2:", b"SWA3:")):
            extra = ()
            if payload.startswith(b"SWA3:"):
                payload, _, raw = payload.partition(b"\n")
                metrics = decode_metrics(raw)
                if metrics is None:
                    return
                extra = (metrics,)
            parts = payload.split(b":", 4)
            if (len(parts) != 5 or parts[1] not in (b"0", b"1", b"?")
                    or parts[2] not in (b"0", b"1", b"?") or parts[3] not in (b"2", b"30", b"60")):
                return
            event = ma_monitor.decode(parts[4])
            if event is not None:
                self.latest[ip] = (time.monotonic(), [x.decode() for x in parts[1:4]], event, *extra)
        elif re.fullmatch(rb"SWA1:[01?]:[01?](?::(?:30|60))?", payload):
            self.latest[ip] = time.monotonic(), payload.decode().split(":")[1:]


def decode_metrics(raw):
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    if "model" in data and (not isinstance(data["model"], str) or not re.fullmatch(
            r"[A-Za-z0-9 .()@+_-]{1,127}", data["model"])):
        return None
    bounds = {"count": 1024, "total": 2**50, "available": 2**50, "swap": 2**50,
              "appRam": 2**50, "pressure": 2, "cpu": 100, "appCpu": 102400}
    for key, value in data.items():
        if key == "model":
            continue
        if key not in bounds or type(value) not in (int, float) or not 0 <= value <= bounds[key]:
            return None
        if key not in ("cpu", "appCpu") and type(value) is not int:
            return None
    if not data.get("count") or not data.get("total") or data.get("available", 0) > data["total"]:
        return None
    if "available" in data:
        data["ram"] = round(100 * (1 - data["available"] / data["total"]), 1)
    return data


def performance(items):
    result = []
    seen = set()
    for d in items:
        if d.get("maintenance") or CHECKS[0] not in d["checks"] or "Demo" in d["checks"]:
            continue
        try:
            local, host = endpoint(d)
        except (ValueError, KeyError, TypeError):
            continue
        if (local, host) in seen:
            continue
        seen.add((local, host))
        receiver = listeners.get(local)
        entry = receiver.latest.get(host) if receiver and host in receiver.allowed else None
        row = dict(name=d["name"], status="missing")
        if entry:
            age = time.monotonic() - entry[0]
            if 0 <= age < expiry(entry):
                row.update(status="legacy")
                if len(entry) == 4:
                    row.update(status="ok", sample=entry[3], stamp=time.time() - age,
                               interval=int(entry[1][2]))
        result.append(row)
    return result


def expiry(entry):
    return int(entry[1][2]) + 7 if len(entry[1]) == 3 else 7


def wake_targets(items, demands):
    by_local = {}
    for d in items:
        if (d["production"] not in demands or d.get("maintenance")
                or CHECKS[0] not in d["checks"] or "Demo" in d["checks"]):
            continue
        try:
            local, host = endpoint(d)
        except (ValueError, KeyError, TypeError):
            continue
        hosts = by_local.setdefault(local, {})
        hosts[host] = hosts.get(host, False) or demands[d["production"]]
    return by_local


def publish_wake(targets):
    for local, receiver in listeners.items():
        receiver.wanted = targets.get(local, {})
        for ip in list(receiver.channels):
            receiver.reply(ip)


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
    ma_monitor.reconcile(items)
    wanted = {}
    multicast = {}
    for d in items:
        if d.get("maintenance") or "Demo" in d["checks"] or not set(CHECKS).intersection(d["checks"]):
            continue
        try:
            local, host = endpoint(d)
        except (ValueError, KeyError, TypeError):
            continue
        wanted.setdefault(local, set()).add(host)
        if CHECKS[0] in d["checks"] and d["options"].get("maNet") == "1":
            multicast.setdefault(local, set()).add(host)
    ma_net.reconcile(multicast)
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
    fresh = entry and 0 <= time.monotonic() - entry[0] < expiry(entry)
    extra = {}
    if name == CHECKS[0]:
        extra = ma_monitor.diagnostic(d, host, fresh and entry[1][0] == "1",
                                      entry[2] if fresh and len(entry) >= 3 else None)
    if not fresh:
        return sample(Hinweis="Kein aktuelles Agentensignal")
    index = CHECKS.index(name)
    value = entry[1][index]
    if value == "?":
        return sample("ok", "ok", Hinweis="Auswahl und Erkennung im Agenten prüfen")
    ok = value == "1"
    labels = ("Läuft", "Nicht gestartet") if index == 0 else ("USB verbunden", "USB getrennt")
    result = sample("ok", "ok", "ok" if ok else "error", Agent=labels[0 if ok else 1], **extra)
    if index == 0 and ok and d["options"].get("maNet") == "1":
        reader = ma_net.readers.get(local)
        info = reader.status(host) if reader else dict(admin="missing", traffic="unknown")
        result["metrics"]["maNet"] = info
        if info["traffic"] == "warning" or info["admin"] in ("warning", "missing"):
            result["signal"] = "warning"
    return result


def linked_devices(db, parent_id, parent, items, *, create=True):
    """Update only direct, unambiguous agent children of this production's Mac."""
    from fastapi import HTTPException
    from .inventory import Device

    if parent.options.get("lightAgent") != "1":
        return []
    try:
        if parent.kind != "Rechner":
            raise ValueError
        local, host = endpoint(parent.model_dump(mode="json"))
    except (ValueError, KeyError, TypeError):
        raise HTTPException(400, "Licht-Mac und lokale StageWatch-IP prüfen.") from None

    updated = []
    for check, name, kind in zip(CHECKS, ("grandMA3 onPC", "grandMA3 DMX-Key"),
                                 ("Lokale Anwendung", "USB-Gerät")):
        matches = [(i, d) for i, d in items.items()
                   if d["production"] == parent.production and parent_id in d["dependencies"]
                   and (check in d["checks"] or d["name"] == name)]
        if len(matches) > 1:
            raise HTTPException(409, f"Mehrere Zuordnungen für {name} am Licht-Mac.")
        if matches:
            i, raw = matches[0]
            if (raw["kind"] != kind or raw["dependencies"] != [parent_id]
                    or raw["checks"] not in ([], [check])):
                raise HTTPException(409, f"Eigene Prüfung für {name} zuerst prüfen.")
            child = Device.model_validate({k: v for k, v in raw.items() if k != "id"})
            if child.checks == [check] and str(child.host) == host and child.options.get("listen_ip") == local:
                continue
        elif create:
            i = None
            child = Device(name=name, production=parent.production, trade=parent.trade,
                           location=parent.location, kind=kind, dependencies=[parent_id])
        else:
            continue
        child.host = parent.host
        child.checks = [check]
        child.options["listen_ip"] = local
        encoded = child.model_dump_json()
        if i is None:
            i = db.execute("INSERT INTO devices(config) VALUES(?)", (encoded,)).lastrowid
        else:
            db.execute("UPDATE devices SET config=? WHERE id=?", (encoded, i))
        updated.append(i)
    return updated
