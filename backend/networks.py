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
