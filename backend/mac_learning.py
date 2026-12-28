"""First contact from existing checks and the local neighbour table only."""

from collections import Counter
from contextlib import contextmanager
import os

from . import device_access, discovery, surfaces


def candidates(items, cache, values, now):
    hosts = Counter(d["host"] for d in items.values())
    addresses = Counter(m for entries in cache.values() for m in entries)
    bound = {
        discovery.mac(d["options"].get("discoveryMac", "")) for d in items.values()
    }
    for i, d in items.items():
        opts, host = d["options"], d["host"]
        if (
            not discovery.direct_host(d)
            or opts.get("discoveryMac")
            or opts.get("learnMac") == "0"
            or hosts[host] != 1
            or len(cache.get(host, ())) != 1
        ):
            continue
        address = next(iter(cache[host]))
        if not discovery.mac(address) or address in bound or addresses[address] != 1:
            continue
        results = values.get(i, ({},))[0]
        specific = set(d["checks"]) - {"Ping", "TCP", "Oberfläche"}
        if len(specific) > 1 or len(opts) >= 64:
            continue
        if opts.get("decoderVia") == "companion" and specific & {"Magewell", "BirdDog"}:
            continue
        # A switch without a configured SNMP reader can initially only answer ping.
        if specific == {"M4250"} and "M4250" not in results:
            specific.clear()
        for name in specific or set(d["checks"]) & {"Ping", "TCP"}:
            r = results.get(name)
            if not r or not 0 <= now - r["stamp"] <= 30:
                continue
            confirmed = (
                r["network"] == "ok" if name == "Ping" else r["communication"] == "ok"
            )
            if confirmed or (
                name == "Magewell"
                and r["network"] == "ok"
                and r["metrics"].get("code") == 37
            ):
                yield i, address, (
                    "M4250" if "M4250" in d["checks"] else name
                ), confirmed and name != "Ping" and name != "TCP"
                break


@contextmanager
def bind_profile(d, address, name, confirmed):
    """Move a working IP profile only with the matching successful adapter read."""
    service = {"Magewell": "magewell", "M4250": "snmpv3-sha"}.get(name)
    if not service:
        yield True
        return
    old = device_access.origin(service, d)
    new = device_access.origin(service, dict(d, options={"discoveryMac": address}))
    if not old or not new:
        yield False
        return
    folder = surfaces.private_folder()
    token = surfaces.credential(old)
    if (
        surfaces.credential(new)
        or (token and not confirmed)
        or (
            folder
            and folder.exists()
            and (
                os.path.lexists(surfaces.key_path(folder, new))
                or (not token and os.path.lexists(surfaces.key_path(folder, old)))
            )
        )
    ):
        yield False
        return
    if not token:
        yield True
        return

    def move(source, target):
        if folder:
            surfaces.key_path(folder, source).rename(surfaces.key_path(folder, target))
        else:
            surfaces.tokens[target] = surfaces.tokens.pop(source)

    move(old, new)
    try:
        yield True
    except BaseException:
        move(new, old)
        raise
