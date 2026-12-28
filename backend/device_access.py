"""Private credential scope and passive destination checks for direct devices."""

import asyncio
from ipaddress import IPv4Address

from . import discovery


def origin(service, d):
    try:
        ip = IPv4Address(d["host"])
        if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_reserved:
            return None
        raw = d.get("options", {}).get("discoveryMac", "")
        address = discovery.mac(raw)
        if raw and not address:
            return None
        target = f"mac:{address}" if address else str(ip)
        return f"{service}:{d['production']}:{d['id']}:{target}"
    except (ValueError, KeyError):
        return None


async def verified(d):
    raw = d.get("options", {}).get("discoveryMac", "")
    if not raw:
        return True
    address = discovery.mac(raw)
    if not address:
        return False
    try:
        nets, own = await asyncio.to_thread(discovery.interfaces)
        arp = await discovery.output("/usr/sbin/arp", "-an")
        cache = discovery.neighbours(arp or "", nets, own)
    except OSError:
        return False
    return cache.get(str(d["host"])) == {address} and sum(
        address in entries for entries in cache.values()
    ) == 1
