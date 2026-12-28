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
                await loop.sock_sendall(sock, key.encode("ascii") + b"\r")
                data = await asyncio.wait_for(loop.sock_recv(sock, 1501), 0.6)
                prefix = key.encode("ascii") + b" "
                if (
                    not data.startswith(prefix)
                    or not data.endswith(b"\r")
                    or len(data) > 1500
                ):
                    raise ValueError()
                value = data[len(prefix) : -1].decode("ascii")
                if not value.isprintable():
                    raise ValueError()
                values[key] = value.strip()
    return values


def parse(values):
    from .telemetry import sample

    mode, mute = values["Mode"], values["Mute"]
    freq = re.fullmatch(r"([0-9]{6}) ([0-9]{1,2}) ([0-9]{1,2})", values["Frequency"])
    if not freq or mute not in ("0", "1") or mode not in ("0", "1"):
        raise ValueError()
    metrics = dict(
        name=values["Name"],
        firmware=values["FirmwareRevision"],
        frequencyMHz=int(freq[1]) / 1000,
        bank=int(freq[2]),
        channel=int(freq[3]),
        mode="Stereo" if mode == "1" else "Mono",
        rfMuted=mute == "1",
    )
    if mute == "1":
        return sample("ok", "ok", "warning", Meldungen=["HF stumm"], **metrics)
    return sample("ok", "ok", "ok", **metrics)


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
        return sample(comm="error", Hinweis="Ungültige IEM-Antwort")
