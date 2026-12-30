"""Sennheiser TI 1254. Single GET requests only, no Push or subscriptions."""

import asyncio
import errno
import re
import socket
import weakref
from ipaddress import IPv4Address

CHECKS = ["Sennheiser SR IEM G4"]
PORT = 53212
# Each event loop serializes polling on the required local UDP port.
_locks = weakref.WeakKeyDictionary()


async def read(host):
    address = IPv4Address(host)
    if address.is_multicast or address.is_unspecified or address.is_reserved:
        raise ValueError()
    loop = asyncio.get_running_loop()
    values = {}
    async with _locks.setdefault(loop, asyncio.Lock()):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setblocking(False)
            sock.bind(("", PORT))
            sock.connect((str(address), PORT))
            for key in ("Mode", "Frequency", "Mute", "Name", "FirmwareRevision"):
                try:
                    await loop.sock_sendall(sock, key.encode("ascii") + b"\r")
                    data = await asyncio.wait_for(loop.sock_recv(sock, 1501), 0.6)
                    prefix = key.encode("ascii") + b" "
                    if data.startswith(prefix) and data.endswith(b"\r") and len(data) <= 1500:
                        value = data[len(prefix) : -1].decode("ascii").strip()
                        if value and value.isprintable():
                            values[key] = value
                except (OSError, UnicodeError):
                    continue
    if not values:
        raise ConnectionError()
    return values


def parse(values):
    from .telemetry import sample

    mode, mute = values.get("Mode"), values.get("Mute")
    freq = re.fullmatch(r"([0-9]{6}) ([0-9]{1,2}) ([0-9]{1,2})", values.get("Frequency", ""))
    if mute not in (None, "0", "1") or mode not in (None, "0", "1"):
        raise ValueError()
    metrics = {}
    if freq:
        metrics.update(frequencyMHz=int(freq[1]) / 1000, bank=int(freq[2]), channel=int(freq[3]))
    if mode is not None:
        metrics["mode"] = "Stereo" if mode == "1" else "Mono"
    if mute is not None:
        metrics["rfMuted"] = mute == "1"
    for field, key in (("Name", "name"), ("FirmwareRevision", "firmware")):
        if values.get(field):
            metrics[key] = values[field]
    if not metrics:
        raise ValueError()
    if mute == "1":
        return sample("ok", "ok", "warning", Meldungen=["HF stumm"], **metrics)
    return sample("ok", "ok", "ok" if freq and mode and mute else "unknown", **metrics)


async def probe(name, d, c, batch):
    from .telemetry import sample

    try:
        async with batch.limit:
            return parse(await read(d["host"]))
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return sample(Hinweis="Lokaler UDP-Port 53212 belegt")
        return sample(comm="error", Hinweis="Keine Antwort vom IEM-Sender")
    except ValueError:
        return sample(Hinweis="Ungültige IEM-Antwort")
