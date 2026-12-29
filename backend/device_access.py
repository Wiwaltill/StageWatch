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


async def verified(d, *, switch=False):
    raw = d.get("options", {}).get("discoveryMac", "")
    if not raw:
        return True
    address = discovery.mac(raw)
    if not address:
        return False
    try:
        nets, own = await asyncio.to_thread(discovery.interfaces)
        arp = await discovery.output("/usr/sbin/arp", "-an", target=(str(d["host"]), address))
        cache = discovery.neighbours(arp or "", nets, own)
    except OSError:
        return False
    host = str(d["host"])
    if cache.get(host) != {address}:
        return False
    # Switch VLAN interfaces may share the management MAC across subnets.
    management = [net for net in nets if IPv4Address(host) in net]
    for ip, entries in cache.items():
        if ip != host and address in entries:
            if not switch or not management or any(IPv4Address(ip) in net for net in management):
                return False
    return True
