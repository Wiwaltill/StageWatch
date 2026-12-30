"""Small bounded SNMP reads. Net-SNMP handles USM and reads host-pinned local credentials."""

import asyncio
import re
from . import device_access, snmp_access
import os
import time
from functools import lru_cache
from ipaddress import IPv4Address
from pathlib import Path
from stat import S_ISREG

CHECKS = ["M4250"]
MIB = ".1.3.6.1.2.1."
SYSTEM = {"description": "1.1.0", "uptime": "1.3.0", "name": "1.5.0"}
IF = {
    "indexName": "31.1.1.1.1",
    "alias": "31.1.1.1.18",
    "speed": "31.1.1.1.15",
    "admin": "2.2.1.7",
    "link": "2.2.1.8",
    "changed": "2.2.1.9",
    "duplex": "10.7.2.1.19",
    "rxBytes": "31.1.1.1.6",
    "txBytes": "31.1.1.1.10",
    "reset": "31.1.1.1.19",
    "rxErrors": "2.2.1.14",
    "txErrors": "2.2.1.20",
    "rxDrops": "2.2.1.13",
    "txDrops": "2.2.1.19",
}
POE = {"poeBudget": "105.1.3.1.1.2.1", "poeUse": "105.1.3.1.1.4.1"}
TEXT = {"description", "name", "indexName", "alias"}


def profile(host):
    directory = Path.home() / ".stagewatch" / "snmp" / host
    conf = directory / "snmp.conf"
    for path in (directory.parent.parent, directory.parent, directory, conf):
        entry = path.lstat()
        if path.is_symlink() or entry.st_uid != os.getuid() or entry.st_mode & 0o077:
            raise PermissionError()
    if not S_ISREG(entry.st_mode):
        raise PermissionError()
    return directory


async def get(host, version, oids):
    if callable(version):
        return await version(MIB, oids)
    managed = isinstance(version, Path)
    directory = version if managed else profile(host)
    if managed:
        version = "3"
    args = ["/usr/bin/snmpget", "-v", version, "-OnQetU", "-t", "1", "-r", "0"]
    if version == "3":
        args.extend(["-l", "authNoPriv" if managed else "authPriv"])
    proc = await asyncio.create_subprocess_exec(
        *args,
        f"udp:{host}:161",
        *(MIB + oid for oid in oids),
        env={
            "SNMPCONFPATH": str(directory),
            "MIBS": "",
            "LC_ALL": "C",
            "SNMP_PERSISTENT_DIR": str(directory),
        },
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), 1.8)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    if proc.returncode:
        raise ConnectionError()
    result = {}
    for line in out.decode("utf8", "replace").splitlines():
        key, sep, value = line.partition(" = ")
        if (
            sep
            and key.startswith(MIB)
            and key[len(MIB) :] in oids
            and not value.startswith(("No Such", "No more variables"))
        ):
            result[key[len(MIB) :]] = value.strip('"')[:180]
    return result


def decode(raw, table):
    return {
        k: raw[oid] if k in TEXT else int(raw[oid])
        for k, oid in table.items()
        if oid in raw and (k in TEXT or raw[oid].isdigit())
    }


def utilization(port, prev, seconds):
    """Restart, discontinuity, changed link or counter wrap discards exactly one interval."""
    if (
        not prev
        or seconds <= 0
        or seconds > 90
        or port.get("link") != 1
        or prev.get("link") != 1
    ):
        return
    if any(
        prev.get(k) != port.get(k) for k in ("changed", "reset", "speed", "ifIndex")
    ):
        return
    for direction in ("rx", "tx"):
        key = direction + "Bytes"
        if key not in port or key not in prev or port[key] < prev[key]:
            continue
        rate = 8 * (port[key] - prev[key]) / seconds / 1_000_000
        if port.get("speed") and rate > port["speed"] * 1.05:
            continue
        port[direction] = round(rate, 3)
        if port.get("speed"):
            port[direction + "Pct"] = round(rate * 100 / port["speed"], 2)


@lru_cache(maxsize=32)
def state(key):
    return {}


async def identify_ports(host, version):
    # Only accept a complete, unambiguous set of physical front-panel names.
    for field in (IF["indexName"], "2.2.1.2"):
        names = {f"{field}.{i}": i for i in range(1, 25)}
        raw = await get(host, version, list(names))
        ports = {}
        for oid, label in raw.items():
            match = re.fullmatch(
                r"(?:(?:gigabit)?ethernet|gi|ge|g)?\s*(?:1/)?0/([1-9]|1[0-2])",
                label.strip(),
                re.I,
            )
            if match:
                number = int(match[1])
                if number in ports:
                    return ()
                ports[number] = names[oid]
        if len(ports) == 12:
            return tuple(ports[n] for n in range(1, 13))
    return ()


async def collect(host, version, indices, poe):
    system = {**SYSTEM, **(POE if poe else {})}
    deadline = asyncio.get_running_loop().time() + (3.8 if isinstance(version, str) else 5.8)
    raw = await get(host, version, list(system.values()))
    head = decode(raw, system)
    if "uptime" not in head and not (head.get("name") or head.get("description")):
        raise ConnectionError()
    if "poeBudget" in head and "poeUse" in head:
        head["poeFree"] = head["poeBudget"] - head["poeUse"]
    head["ports"] = []
    try:
        # Keep a confirmed system response even when a port table times out.
        async with asyncio.timeout_at(deadline):
            await collect_ports(host, version, indices, poe, head, raw)
    except OSError:
        head["Hinweis"] = "Portdaten unvollständig"
    return head


async def collect_ports(host, version, indices, poe, head, raw):
    if not indices:
        indices = await identify_ports(host, version)
        if not indices:
            head.update(
                ports=[],
                Hinweis="SNMP verbunden · Portnamen nicht eindeutig. Portindizes manuell prüfen.",
            )
            return head
    tables = []
    for number, index in enumerate(indices, 1):
        table = {k: f"{oid}.{index}" for k, oid in IF.items()}
        if poe and number <= 8:
            table["poe"] = f"105.1.1.1.6.1.{number}"
        tables.append(table)
    queries = [oid for table in tables for oid in table.values()]
    for start in range(0, len(queries), 28):
        try:
            raw.update(await get(host, version, queries[start : start + 28]))
        except OSError:
            head["Hinweis"] = "Portdaten unvollständig"
            break
    head["ports"] = [
        dict(number=i + 1, ifIndex=indices[i], **decode(raw, t))
        for i, t in enumerate(tables)
    ]


async def probe(name, d, c, batch):
    from .telemetry import sample

    options = d.get("options", {})
    host = str(IPv4Address(d["host"]))
    version = options.get("snmpVersion") or "3"
    token = snmp_access.credentials(d)
    try:
        if version not in ("3", "2c"):
            raise ValueError()
        interval = int(options.get("snmpInterval") or 10)
        if not 5 <= interval <= 25:
            raise ValueError()
        manual = options.get("ifIndices") or ""
        indices = tuple(int(x) for x in manual.split(",")) if manual else ()
        if (manual or not token) and (
            len(set(indices)) != 12
            or len(indices) != 12
            or not all(0 < x <= 2147483647 for x in indices)
        ):
            raise ValueError()
        required = {
            int(x) for x in options.get("linkRequired", "").split(",") if x.strip()
        }
        if not required <= set(range(1, 13)):
            raise ValueError()
    except ValueError:
        return sample(
            Hinweis="12 eindeutige ifIndex-Werte, Pflichtports und Intervall prüfen"
        )
    poe = options.get("snmpPoe") == "1"
    discover = options.get("portDiscovery", "1") == "1"
    memory = state(
        (
            d["production"],
            d["id"],
            host,
            snmp_access.key(d),
            version,
            indices,
            poe,
            discover,
            interval,
            tuple(sorted(required)),
        )
    )
    if time.monotonic() < memory.get("next", 0):
        return memory["result"]
    try:
        async with batch.limit:
            if token and not await device_access.verified(d, switch=True):
                return sample(Hinweis="Switch-MAC nicht eindeutig bestätigt")
            if token.count(":") == 2:
                from .snmp_sha512 import reader

                async with reader(host, token) as read:
                    head = await asyncio.wait_for(collect(host, read, indices, poe), 6)
                    if discover or poe:
                        from .switch_links import enrich

                        try:
                            await asyncio.wait_for(
                                enrich(
                                    head,
                                    read,
                                    [
                                        item
                                        for item in getattr(batch, "items", [])
                                        if item["production"] == d["production"]
                                    ],
                                    poe,
                                    discover,
                                ),
                                4,
                            )
                        except Exception:
                            head["portNote"] = "Zusätzliche Portdaten unvollständig"
            elif token:
                with snmp_access.temporary_profile(token) as folder:
                    head = await asyncio.wait_for(
                        collect(host, folder, indices, poe), 6
                    )
            else:
                head = await asyncio.wait_for(collect(host, version, indices, poe), 4)
        previous = memory.get("head", {})
        if "uptime" in previous and "uptime" in head:
            elapsed = (head["uptime"] - previous["uptime"]) / 100
            for port, old in zip(head["ports"], previous.get("ports", [])):
                if port["ifIndex"] == old["ifIndex"]:
                    utilization(port, old, elapsed)
        memory["head"] = head
        missing = [
            x["number"]
            for x in head["ports"]
            if x.get("link") in (2, 6, 7) and x["number"] in required
        ]
        head["linkLoss"] = missing
        if head["ports"] and not any("link" in x for x in head["ports"]):
            head["Hinweis"] = "Keine Portstatusdaten. ifIndex und SNMP-Sicht prüfen."
        known = {x["number"] for x in head["ports"] if x.get("link") in (1, 2, 6, 7)}
        incomplete = required - known
        if incomplete:
            head["Hinweis"] = "Pflichtportstatus fehlt: " + ", ".join(map(str, sorted(incomplete)))
        op = "error" if missing else "warning" if incomplete else "unknown"
        result = sample("ok", "ok", op, **head)
    except (PermissionError, FileNotFoundError):
        result = sample(
            Hinweis="Lokales Net-SNMP-Profil, Dateirechte und /usr/bin/snmpget prüfen"
        )
    except (OSError, asyncio.TimeoutError):
        result = sample(
            "unknown",
            "error",
            Hinweis="SNMP ohne gültige Antwort. Routing, Leserechte und Profil prüfen.",
        )
    memory.update(result=result, next=time.monotonic() + interval)
    return result
