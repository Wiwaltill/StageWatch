"""IPv4 group labels from local interfaces. The OS always selects the actual route."""

import socket
from ipaddress import IPv4Address, IPv4Network

import psutil


def active_subnets(stats, addresses):
    groups = {}
    for name, entries in addresses.items():
        if name not in stats or not stats[name].isup:
            continue
        for address in entries:
            if address.family != socket.AF_INET or not address.netmask:
                continue
            try:
                ip = IPv4Address(address.address)
                net = IPv4Network((address.address, address.netmask), strict=False)
            except ValueError:
                continue
            if (
                ip.is_loopback
                or ip.is_unspecified
                or ip.is_multicast
                or not net.prefixlen
            ):
                continue
            groups.setdefault(net, set()).add(name)
    return {
        net: sorted(groups[net])
        for net in sorted(groups, key=lambda n: (-n.prefixlen, n.network_address))
    }


def receiver_ip(peer, previous=None):
    """Choose one on-link IPv4 without network probes or a default-route guess."""
    if not peer:
        return None
    target = IPv4Address(peer)
    try:
        stats, addresses = psutil.net_if_stats(), psutil.net_if_addrs()
    except (OSError, psutil.Error):
        return None
    candidates = []
    for name, entries in addresses.items():
        for entry in entries:
            if entry.family != socket.AF_INET:
                continue
            if entry.address == str(target):
                return None
            if not entry.netmask or name not in stats or not stats[name].isup:
                continue
            try:
                net = IPv4Network((entry.address, entry.netmask), strict=False)
            except ValueError:
                continue
            if net.prefixlen and target in net and target not in (
                net.network_address, net.broadcast_address
            ):
                candidates.append(entry.address)
    if len(candidates) == 1:
        return candidates[0]
    return previous if candidates.count(previous) == 1 else None


def connected_networks():
    try:
        return list(active_subnets(psutil.net_if_stats(), psutil.net_if_addrs()))
    except (OSError, psutil.Error):
        return []


def group_for(host, subnets):
    if not host:
        return ""
    ip = IPv4Address(host)
    if ip.is_loopback:
        return "Lokal"
    for net, interfaces in subnets.items():
        if ip in net:
            # Shared subnets do not tell us which interface the routing table prefers.
            return f"{net} · {interfaces[0]}" if len(interfaces) == 1 else str(net)
    return "Automatische Route"
