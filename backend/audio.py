"""Read-only Shure QLXD4 and Midas M32R adapters. Polling, no subscriptions."""

import asyncio
import ipaddress
import re
import socket

from . import osc
from .show import port, reading

CHECKS = ["Shure QLXD4", "Midas M32R"]
SHURE, MIDAS = CHECKS
TX_TYPES = {"QLXD1", "QLXD2", "ULXD1", "ULXD2", "ULXD6", "ULXD8"}
BATT_TYPES = {"ALKA", "LION", "LITH", "NIMH"}
BASE = ("DEVICE_ID", "1 CHAN_NAME", "1 FREQUENCY", "1 TX_TYPE", "1 ENCRYPTION_WARNING")
BATTERY = ("1 BATT_TYPE", "1 BATT_BARS")
LITHIUM = ("1 BATT_CHARGE", "1 BATT_RUN_TIME")
MUTE = ("1 TX_MUTE_STATUS",)
QUERIES = BASE + BATTERY + LITHIUM + MUTE


def shure_report(packet, values):
    """Only parse known ASCII reports, including unsolicited samples if present."""
    try:
        text = packet.decode("ascii").strip()
    except UnicodeError:
        return
    sample = re.fullmatch(r"< SAMPLE 1 ALL (AX|XB|XX) (\d{3}) (\d{3}) >", text)
    if sample:
        antenna, rf, audio = sample.groups()
        if int(rf) <= 115 and int(audio) <= 50:
            values.update(antenna=antenna, rf=int(rf), audio=int(audio))
        return
    report = re.fullmatch(r"< REP ((?:1 )?[A-Z_]+) (.+) >", text)
    if not report:
        return
    key, value = report.groups()
    if key not in QUERIES:
        return
    if key in ("DEVICE_ID", "1 CHAN_NAME"):
        if re.fullmatch(r"\{[ -~]{0,8}\}", value):
            values[key] = value[1:-1].strip()
    elif key == "1 FREQUENCY":
        if re.fullmatch(r"\d{6}", value) and value != "000000":
            values[key] = value[:3] + "." + value[3:]
    elif key == "1 TX_TYPE":
        if value in TX_TYPES | {"UNKN"}:
            values[key] = value
    elif key == "1 BATT_TYPE":
        if value in BATT_TYPES | {"UNKN"}:
            values[key] = value
    elif key in ("1 TX_MUTE_STATUS", "1 ENCRYPTION_WARNING"):
        if value in {"ON", "OFF", "UNKN"}:
            values[key] = value
    else:
        digits, maximum = {
            "1 BATT_BARS": (3, 5),
            "1 BATT_CHARGE": (3, 100),
            "1 BATT_RUN_TIME": (5, 65531),
        }[key]
        if len(value) == digits and value.isdigit():
            values[key] = int(value) if int(value) <= maximum else None


def radio_result(values):
    if not any(k in values for k in BASE[:3]):
        return reading("ok", "error", Hinweis="Keine gültige QLX-D-Antwort")
    keys = {
        "DEVICE_ID": "receiver",
        "1 CHAN_NAME": "channel",
        "1 FREQUENCY": "frequency",
        "1 ENCRYPTION_WARNING": "encryption",
        "1 TX_TYPE": "transmitter",
        "antenna": "antenna",
        "rf": "rf",
        "audio": "audio",
    }
    tx = values.get("1 TX_TYPE")
    if tx in TX_TYPES:
        keys.update({"1 BATT_TYPE": "chemistry", "1 BATT_BARS": "battery_bars"})
        if values.get("1 BATT_TYPE") == "LION":
            keys.update(
                {
                    "1 BATT_CHARGE": "battery_percent",
                    "1 BATT_RUN_TIME": "battery_minutes",
                }
            )
        if tx in ("ULXD6", "ULXD8"):
            keys["1 TX_MUTE_STATUS"] = "mute"
    m = {label: values[k] for k, label in keys.items() if values.get(k) is not None}
    warning = m.get("encryption") == "ON"
    if warning:
        m["Warnung"] = "Verschlüsselungswarnung"
    return reading("ok", "ok", "warning" if warning else "unknown", **m)


async def radio(host, number):
    reader, writer = await asyncio.open_connection(host, number, limit=2048)
    values = {}

    async def request(keys):
        for key in keys:
            writer.write(f"< GET {key} >".encode("ascii"))
            await writer.drain()
            await asyncio.sleep(0.05)
        # Replies may arrive in fragments, out of order or unsolicited.
        for _ in range(32):
            if all(key in values for key in keys):
                break
            try:
                packet = await asyncio.wait_for(reader.readuntil(b">"), 0.18)
            except asyncio.TimeoutError:
                break
            shure_report(packet, values)

    try:
        await request(BASE)
        tx = values.get("1 TX_TYPE")
        if tx in TX_TYPES:
            await request(BATTERY)
            if values.get("1 BATT_TYPE") == "LION":
                await request(LITHIUM)
            if tx in ("ULXD6", "ULXD8"):
                await request(MUTE)
    except (asyncio.IncompleteReadError, ConnectionError):
        if not values:
            raise
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except ConnectionError:
            pass
    return radio_result(values)


SHOW = "/-show/showfile/show/name"
SLOT = "/-show/prepos/current"
CLOCK = "/-prefs/clocksource"
RATE = "/-prefs/clockrate"


def strips(value, limit):
    if not value.strip():
        return ()
    parts = [s.strip() for s in value.split(",")]
    if len(parts) > 8 or any(
        not re.fullmatch(r"[0-9]{1,2}", s) or not 1 <= int(s) <= limit for s in parts
    ):
        raise ValueError("Kanalauswahl")
    return tuple(dict.fromkeys(map(int, parts)))


class Replies(asyncio.DatagramProtocol):
    def __init__(self):
        self.values = {}
        self.pending = set()
        self.done = asyncio.Event()

    def datagram_received(self, payload, addr):
        if len(payload) > 512:
            return
        try:
            path, args = osc.decode(payload)
        except ValueError:
            return
        if path not in self.pending:
            return
        if path == "/xinfo":
            if len(args) != 4 or not all(isinstance(s, str) for s in args):
                return
            self.values[path] = args
        elif len(args) == 1:
            self.values[path] = args[0]
        else:
            return
        self.pending.remove(path)
        if not self.pending:
            self.done.set()

    async def ask(self, transport, paths, timeout):
        self.done.clear()
        for path in paths:
            self.pending.add(path)
            self.done.clear()
            transport.sendto(osc.message(path))
            await asyncio.sleep(0.02)
        try:
            await asyncio.wait_for(self.done.wait(), timeout)
        except asyncio.TimeoutError:
            pass


def mixer_result(values, targets):
    _, name, model, firmware = values["/xinfo"]
    m = dict(mixer=name[:80], model=model[:24], firmware=firmware[:32])
    if model != "M32R":
        return reading("ok", "warning", Hinweis="Erwartet wird M32R", **m)
    for path, labels, key in [
        (CLOCK, ("Intern", "AES50 A", "AES50 B", "Erweiterungskarte"), "clock"),
        (RATE, ("48 kHz", "44,1 kHz"), "rate"),
    ]:
        n = values.get(path)
        if type(n) == int and 0 <= n < len(labels):
            m[key] = labels[n]
    if isinstance(values.get(SHOW), str):
        m["show"] = values[SHOW][:80]
    if type(values.get(SLOT)) == int and values[SLOT] >= 0:
        m["slot"] = values[SLOT]
    m["strips"] = []
    for base in targets:
        label = values.get(base + "/config/name")
        on = values.get(base + "/mix/on")
        m["strips"].append(
            dict(
                id=base,
                name=label[:24] if isinstance(label, str) else "",
                mute=on == 0 if type(on) == int and on in (0, 1) else None,
            )
        )
    return reading("ok", "ok", **m)


async def mixer(host, number, channels, buses):
    # A connected unicast socket filters responses by IP and port.
    transport, replies = await asyncio.get_running_loop().create_datagram_endpoint(
        Replies, remote_addr=(host, number), family=socket.AF_INET
    )
    try:
        await replies.ask(transport, ["/xinfo"], 0.6)
        identity = replies.values.get("/xinfo")
        if not identity:
            return reading(comm="error", Hinweis="Keine gültige OSC-Antwort")
        targets = [
            f"/{prefix}/{n:02}"
            for prefix, indices in (("ch", channels), ("bus", buses))
            for n in indices
        ]
        if identity[2] == "M32R":
            paths = [SHOW, SLOT, CLOCK, RATE] + [
                base + s for base in targets for s in ("/config/name", "/mix/on")
            ]
            await replies.ask(transport, paths, 0.3)
        return mixer_result(replies.values, targets)
    finally:
        transport.close()


async def probe(name, d, c, batch):
    try:
        host = ipaddress.IPv4Address(d["host"])
        if host.is_multicast or host.is_unspecified or int(host) == 0xFFFFFFFF:
            raise ValueError
        opts = d.get("options", {})
        if name == SHURE:
            fn, args = radio, (str(host), port(opts.get("shure_port") or 2202))
        elif name == MIDAS:
            fn, args = mixer, (
                str(host),
                port(opts.get("midas_port") or 10023),
                strips(opts.get("midas_channels", ""), 32),
                strips(opts.get("midas_buses", ""), 16),
            )
        else:
            raise ValueError
    except (ValueError, TypeError, KeyError):
        return reading(Hinweis="Adresse, Port oder Kanalauswahl ungültig")

    async def read():
        try:
            async with batch.limit:
                return await asyncio.wait_for(fn(*args), 2.1)
        except (
            OSError,
            asyncio.TimeoutError,
            asyncio.IncompleteReadError,
            asyncio.LimitOverrunError,
        ):
            return reading(comm="error", Hinweis="Keine vollständige Geräteantwort")

    key = ("audio", name, args)
    if key not in batch.cache:
        batch.cache[key] = asyncio.create_task(read())
    return await batch.cache[key]
