"""Match existing inventory against local macOS neighbour and Bonjour data."""

import asyncio
from collections import Counter, defaultdict
from ipaddress import IPv4Address
import os
import re
import socket
import sys

import psutil

from .networks import active_subnets
from .check_defaults import prepared_checks

SERVICES = ("_http._tcp", "_https._tcp", "_blackmagic._tcp", "_shure._tcp")


def mac(value):
    parts = re.split("[:-]", value.strip().lower())
    if len(parts) != 6 or not all(re.fullmatch("[a-f0-9]{1,2}", x) for x in parts):
        return ""
    if int(parts[0], 16) & 1 or not any(int(x, 16) for x in parts):
        return ""
    return ":".join(x.zfill(2) for x in parts)


def key(value):
    return re.sub(r"[ _-]+", " ", value.strip().casefold())


def physical(d):
    return (
        d["kind"] in ("Netzwerkgerät", "Rechner")
        and not d["maintenance"]
        and d["profile"] not in ("Sony", "Hisense")
        and not re.search(r"\b(sony|hisense)\b", d["name"], re.I)
    )


def tracks_address(d):
    return direct_host(d) and bool(d.get("options", {}).get("discoveryMac"))


def direct_host(d):
    return (
        physical(d)
        and bool(d["host"])
        and bool(d["checks"])
        and set(d["checks"]) <= {
            "Ping", "TCP", "M4250", "Magewell", "BirdDog", "Oberfläche",
            "Sennheiser SR IEM G4", "Shure QLXD4", "Midas M32R",
        }
    )


def eligible(d):
    return (
        physical(d)
        and not d["instance"]
        and not d["host"]
        and d["checks"] in ([], ["Ping"], prepared_checks(d["name"], d["kind"]))
    )


def interfaces():
    try:
        addresses = psutil.net_if_addrs()
        return active_subnets(psutil.net_if_stats(), addresses), {
            a.address
            for entries in addresses.values()
            for a in entries
            if a.family == socket.AF_INET
        }
    except (OSError, psutil.Error):
        return {}, set()


def local(ip, nets, own, interface=None):
    try:
        addr = IPv4Address(ip)
    except ValueError:
        return False
    if (
        ip in own
        or addr.is_loopback
        or addr.is_unspecified
        or addr.is_multicast
        or addr.is_reserved
    ):
        return False
    for net, links in nets.items():
        if addr in net:
            return (
                len(links) == 1
                and (not interface or interface in links)
                and addr not in (net.network_address, net.broadcast_address)
            )
    return False


def neighbours(text, nets, own):
    result = defaultdict(set)
    for line in text.splitlines():
        m = re.search(r"\(([0-9.]+)\) at (\S+) on (\S+)", line)
        if not m or "permanent" in line:
            continue
        ip, raw, link = m.groups()
        identity = mac(raw)
        if identity and local(ip, nets, own, link):
            result[ip].add(identity)
    return result


def announcements(text):
    for line in text.splitlines():
        if line.startswith((";", "#")):
            continue
        m = re.match(
            r"^(.+?)\._[\w-]+\._tcp\.?\s+SRV\s+\d+\s+\d+\s+\d+\s+([a-z0-9-]{1,63}\.local\.)(?:\s|$)",
            line,
            re.I,
        )
        if m:
            name = m[1].replace(r"\032", " ").replace(r"\ ", " ").replace(r"\.", ".")
            yield key(name), m[2].lower()


async def arp_output(proc, target=None):
    """Keep resolved neighbours only. Never authorize from a partial snapshot."""
    data = bytearray()
    try:
        async with asyncio.timeout(5):
            async for line in proc.stdout:
                if b"(incomplete)" in line:
                    continue
                if target:
                    # Keep conflicts at the target IP and aliases of the target MAC,
                    # including entries at the very end of a large table.
                    match = re.search(rb"\(([0-9.]+)\) at (\S+) on ", line)
                    if not match:
                        continue
                    host, address = target
                    if match[1].decode() != host and mac(match[2].decode()) != address:
                        continue
                data.extend(line)
            if await proc.wait() != 0:
                return None
    except (TimeoutError, ValueError, OSError):
        return None
    finally:
        if proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            await proc.communicate()
    return data.decode(errors="replace")


async def output(*args, target=None):
    # Fixed system executables only. Never invoke a shell or open advertised URLs.
    try:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={"LC_ALL": "C"},
        )
    except OSError:
        return None
    if args == ("/usr/sbin/arp", "-an"):
        return await arp_output(proc, target)
    data = bytearray()
    try:
        try:
            async with asyncio.timeout(2):
                while len(data) < 512 * 1024:
                    chunk = await proc.stdout.read(8192)
                    if not chunk:
                        break
                    data.extend(chunk)
        except TimeoutError:
            pass
    finally:
        if proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        await proc.communicate()
    if len(data) >= 512 * 1024:
        return None
    return data.decode(errors="replace") if data or proc.returncode == 0 else None


async def resolve(host):
    try:
        values = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                host, None, family=socket.AF_INET, type=socket.SOCK_STREAM
            ),
            2,
        )
        return {x[4][0] for x in values}
    except (OSError, TimeoutError):
        return set()


async def discover(items, observed=None):
    if sys.platform != "darwin" or os.getenv("STAGEWATCH_DISABLE_DISCOVERY") == "1":
        return {}, ["Netzsuche deaktiviert"]
    nets, own = await asyncio.to_thread(interfaces)
    if not nets:
        return {}, ["Kein aktives IPv4-Netz erkannt"]
    wanted = {key(x["name"]) for x in items.values() if eligible(x)}
    arp, *zones = await asyncio.gather(
        output("/usr/sbin/arp", "-an"),
        *(output("/usr/bin/dns-sd", "-Z", service, "local.") for service in SERVICES),
    )
    cache = neighbours(arp or "", nets, own)
    if observed is not None:
        observed.update(cache)
    targets = defaultdict(set)
    for zone in zones:
        for name, host in announcements(zone or ""):
            for candidate in {name, key(host[:-7])} & wanted:
                targets[candidate].add(host)
    # Only resolve exact inventory matches. No address ranges, port probes or TXT storage.
    hosts = sorted({next(iter(v)) for v in targets.values() if len(v) == 1})
    resolved = dict(zip(hosts, await asyncio.gather(*(resolve(h) for h in hosts))))
    names = {}
    for name, values in targets.items():
        if len(values) == 1:
            ips = resolved[next(iter(values))]
            if len(ips) == 1 and local(next(iter(ips)), nets, own):
                names[name] = next(iter(ips))
    notes = [f"{len(nets)} IPv4-Netze · {len(cache)} lokale Nachbareinträge"]
    if arp is None:
        notes.append("Nachbartabelle nicht verfügbar")
    if all(z is None for z in zones):
        notes.append("Keine Bonjour-Meldungen")
    return match(items, cache, names), notes


def match(items, cache, names):
    owners = Counter(key(d["name"]) for d in items.values())
    hardware = Counter(
        mac(d.get("options", {}).get("discoveryMac", "")) for d in items.values()
    )
    claimed = {d["host"] for d in items.values() if d["host"]}
    proposals = {}
    for i, d in items.items():
        name = key(d["name"])
        if not tracks_address(d) and (not eligible(d) or owners[name] != 1):
            continue
        raw = d.get("options", {}).get("discoveryMac", "")
        addr = names.get(name)
        if raw:
            identity = mac(raw)
            hits = [ip for ip, ids in cache.items() if identity in ids]
            if (
                not identity
                or hardware[identity] != 1
                or len(hits) != 1
                or (addr and addr != hits[0])
            ):
                continue
            addr = hits[0]
        if addr and addr not in claimed and len(cache.get(addr, ())) <= 1:
            proposals[i] = (addr, "MAC-Adresse" if raw else "Bonjour")
    counts = Counter(ip for ip, _ in proposals.values())
    return {i: v for i, v in proposals.items() if counts[v[0]] == 1}
