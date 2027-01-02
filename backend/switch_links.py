"""Read-only M4250 observations. Keep MAC tables local to a single poll."""

import asyncio
import json
from collections import defaultdict
import re

import psutil

from . import discovery
from .inventory import parents
from .lacp import FORWARDING

FDB = "1.3.6.1.2.1.17.7.1.2.2.1.2"
BRIDGE = "1.3.6.1.2.1.17.1.4.1.2"
LLDP = "1.0.8802.1.1.2.1.4.1.1."
OUTPUT = ".1.3.6.1.4.1.4526.10.15.1.1.1.2.1."


def identities(items, arp):
    by_ip = defaultdict(set)
    for ip, raw in re.findall(r"\(([0-9.]+)\) at (\S+) on ", arp):
        value = discovery.mac(raw)
        if value:
            by_ip[ip].add(value)
    by_mac = defaultdict(set)
    for d in items:
        if "M4250" in d["checks"] or d["kind"] not in ("Netzwerkgerät", "Rechner"):
            continue
        addresses = by_ip.get(d.get("host"), set())
        fixed = discovery.mac(d.get("options", {}).get("discoveryMac", ""))
        if fixed:
            addresses = {fixed}
        if len(addresses) == 1:
            by_mac[next(iter(addresses))].add(d["id"])
    return {mac: next(iter(ids)) for mac, ids in by_mac.items() if len(ids) == 1}


def local_macs():
    return {
        discovery.mac(a.address)
        for entries in psutil.net_if_addrs().values()
        for a in entries
        if a.family == psutil.AF_LINK
    } - {""}


def match(ports, fdb, bridge, chassis, names, remote, known, own):
    learned = defaultdict(set)
    for key, port in fdb.items():
        if len(key) == 7 and all(0 <= n <= 255 for n in key[1:]):
            mac = ":".join(f"{n:02x}" for n in key[1:])
            learned[bridge.get((int(port),))].add(mac)
    for port in ports:
        if port.get("link") != 1:
            continue
        number = port["number"]
        addresses = learned.get(str(port["ifIndex"]), set())
        peers = [k for k in chassis if len(k) == 3 and k[1] == number]
        if len(peers) > 1:
            continue
        if peers:
            peer = peers[0]
            uplink = re.fullmatch(r"0/(\d+)", remote.get(peer, ""))
            if uplink:
                port["peerName"] = names.get(peer, "")
                port["peerPort"] = int(uplink[1])
                port["peer"] = f'{names.get(peer) or "Switch"} · Port {uplink[1]}'
                continue
            mac = discovery.mac(chassis[peer])
            if mac and mac in addresses:
                addresses = {mac}
        if len(addresses) == 1:
            mac = next(iter(addresses))
            if mac in known:
                port["observedDevice"] = known[mac]
            elif mac in own:
                port["peer"] = "StageWatch-Mac"
        elif len(addresses) > 1:
            port["peer"] = "Mehrere MAC-Adressen"


LACP = "1.2.840.10006.300.43.1.2.1.1."
VLAN = "1.3.6.1.2.1.17.7.1.4."


def bond_peers(output):
    """Match the selected Mac member to its remote system and actor port."""
    result = {}
    for line in output.splitlines():
        member = re.search(r"bond interface: (en[0-9]+) ", line)
        peer = re.search(r"partner system: [^,]+,([0-9a-fA-F:]+) .*?port: (0x[0-9a-fA-F]+)", line)
        states = re.findall(r"state: (0x[0-9a-fA-F]+)", line)
        if (member and peer and f"{member[1]} (selected)" in output and len(states) == 2
                and all(int(v, 16) & FORWARDING == FORWARDING for v in states)):
            mac = discovery.mac(peer[1])
            if mac:
                result[mac, str(int(peer[2], 16))] = member[1]
    return result


def member(bits, number):
    # Q-BRIDGE PortList begins at bridge port 1, most significant bit first.
    if not bits or not 1 <= number <= len(bits) * 8:
        return None
    return bool(bits[(number - 1) // 8] & (128 >> ((number - 1) % 8)))


async def port_networks(ports, bridge, read):
    aggregates = await read.table(LACP + "13")
    labels, actors, numbers, peers = {}, {}, {}, {}
    if any(v != "0" for v in aggregates.values()):
        labels = await read.table("1.3.6.1.2.1.31.1.1.1.1")
        actors = await read.table(LACP + "3", binary=True)
        numbers = await read.table(LACP + "14")
        peers = bond_peers(await discovery.output("/sbin/ifconfig", "-b", "bond0") or "")
    by_index = defaultdict(list)
    for key, index in bridge.items():
        if len(key) == 1:
            by_index[index].append(key[0])
    targets = []
    for port in ports:
        key = (port["ifIndex"],)
        agg = aggregates.get(key, "0")
        if agg.isdecimal() and int(agg):
            label = labels.get((int(agg),), "")
            port["lag"] = label.upper() if re.fullmatch(r"lag [0-9]+", label, re.I) else "LAG"
            adapter = peers.get((actors.get(key, b"").hex(":"), numbers.get(key)))
            if adapter and port.get("link") == 1 and not port.get("peerName"):
                port["peer"] = f"Haupt-Mac · {adapter}"
        indices = by_index[agg if agg != "0" else str(key[0])]
        if len(indices) == 1:
            targets.append((port, indices[0]))
    egress = await read.table(VLAN + "2.1.4", binary=True)
    untagged = await read.table(VLAN + "2.1.5", binary=True)
    names = await read.table(VLAN + "3.1.1")
    for port, index in targets:
        rows = []
        for key, bits in sorted(egress.items()):
            if len(key) != 2 or key[0] != 0 or not 1 <= key[1] <= 4094 or not member(bits, index):
                continue
            vid = key[1]
            row = dict(id=vid, name=names.get((vid,), "")[:32])
            plain = member(untagged.get(key), index)
            if plain is not None:
                row["tagged"] = not plain
            rows.append(row)
        if rows:
            port["vlans"] = rows


async def enrich(head, read, items, poe, discover):
    ports = head.get("ports", [])
    if not ports or not head.get("description", "").startswith("M4250-10G2F-PoE+"):
        return
    if poe:
        raw = await read(OUTPUT, [str(n) for n in range(1, 9)])
        for p in ports:
            value = raw.get(str(p["number"]), "")
            if value.isdigit() and p.get("poe") in (1, 2, 3) and int(value) <= 32000:
                p["poeWatts"] = int(value) / 1000
    if discover:
        arp = await discovery.output("/usr/sbin/arp", "-an")
        bridge = await read.table(BRIDGE)
        chassis = await read.table(LLDP + "5")
        names = await read.table(LLDP + "9")
        remote = await read.table(LLDP + "7")
        fdb = await read.table(FDB)
        match(
            ports,
            fdb,
            bridge,
            chassis,
            names,
            remote,
            identities(items, arp or ""),
            await asyncio.to_thread(local_macs),
        )
        await port_networks(ports, bridge, read)


def assignments(items):
    index = {d["id"]: d for d in items}
    seen = defaultdict(set)
    for sw in items:
        result = sw.get("results", {}).get("M4250", {})
        if (
            sw.get("stale")
            or sw.get("maintenance")
            or result.get("communication") != "ok"
        ):
            continue
        for p in result["metrics"].get("ports", []):
            target = index.get(p.get("observedDevice"))
            if (
                target
                and target["production"] == sw["production"]
                and p.get("link") == 1
            ):
                seen[target["id"]].add((sw["id"], str(p["number"])))
    links = {}
    for key, candidates in seen.items():
        d = index[key]
        if (
            d["options"].get("autoPort") == "0"
            or len(candidates) != 1
            or (d.get("switch") and d["options"].get("autoPort") != "1")
        ):
            continue
        switch, number = next(iter(candidates))
        todo, visited = [switch], set()
        while todo:
            node = todo.pop()
            if node in index and node not in visited:
                visited.add(node)
                if node == key:
                    break
                todo.extend(parents(index[node]))
        if key not in visited:
            links[key] = (switch, number)
    return links


def port_history(db, items, *, record=False):
    """One last confirmed device per physical port, independent of inventory wiring."""
    devices = {d["id"]: d for d in items}
    for sw in items:
        if "M4250" not in sw["checks"]:
            continue
        pid = sw["production"]
        section = f"portHistory:{sw['id']}"
        row = db.execute("SELECT value FROM preferences WHERE pid=? AND section=?",
                         (pid, section)).fetchone()
        saved = json.loads(row[0]) if row else {}
        history = {port: i for port, i in saved.items()
                   if i in devices and devices[i]["production"] == pid}
        if not record:
            if history:
                sw["lastPorts"] = {port: devices[i]["name"] for port, i in history.items()}
            continue
        result = sw.get("results", {}).get("M4250", {})
        if sw.get("stale") or sw.get("maintenance") or result.get("communication") != "ok":
            continue
        for port in result["metrics"].get("ports", []):
            if port.get("link") != 1:
                continue
            key = str(port["number"])
            target = devices.get(port.get("observedDevice"))
            if (target and target["production"] == pid and target.get("portObserved")
                    and target["switch"] == sw["id"] and target["switch_port"] == key):
                history[key] = target["id"]
            elif port.get("peer") or port.get("observedDevice"):
                history.pop(key, None)
        if saved != history:
            db.execute("INSERT OR REPLACE INTO preferences(pid,section,value) VALUES(?,?,?)",
                       (pid, section, json.dumps(history)))
