"""Bonjour service metadata only. Never resolve a media connection or open a receiver."""
import asyncio
from collections import defaultdict
import os
import re
import sys

from . import discovery

CHECK = "NDI-Quelle"


def parse(zone):
    endpoints = defaultdict(set)
    for line in zone.splitlines():
        match = re.fullmatch(
            r"(.+?)\._ndi\._tcp\.?\s+SRV\s+\d+\s+\d+\s+(\d+)\s+(\S+).*", line, re.I
        )
        if not match:
            continue
        service, port, host = match.groups()
        name = service.replace(r"\032", " ").replace(r"\.", ".").replace(r"\ ", " ")
        if name.isprintable() and len(name) <= 200:
            endpoints[name].add((host.lower(), port))
    return sorted(name for name, targets in endpoints.items() if len(targets) == 1)[:128]


async def browse():
    if sys.platform != "darwin" or os.getenv("STAGEWATCH_DISABLE_DISCOVERY") == "1":
        return None
    data = await discovery.output("/usr/bin/dns-sd", "-Z", "_ndi._tcp", "local.")
    return parse(data) if data is not None else None


async def observe(batch, name):
    from .telemetry import sample

    if "ndi-bonjour" not in batch.cache:
        batch.cache["ndi-bonjour"] = asyncio.create_task(browse())
    names = await asyncio.shield(batch.cache["ndi-bonjour"])
    if names is None:
        return sample(Hinweis="Bonjour nicht verfügbar")
    visible = name in names
    return sample(comm="ok" if visible else "unknown", senderSource=name,
                  announced=visible, Hinweis="Angekündigt · Bildfluss ungeprüft" if visible
                  else "Keine eindeutige NDI-Ankündigung")


def assign(items, names, changes, report):
    from .inventory import Device

    if names is None:
        return
    report["notes"].append("NDI · " + (", ".join(names) or "keine Ankündigung"))
    claims = defaultdict(list)
    for i, d in items.items():
        if d["kind"] != "Netzwerkstream":
            continue
        target = d.get("options", {}).get("ndiName")
        label = d["name"].removeprefix("NDI · ").casefold()
        hits = [n for n in names if n == target] if target else [
            n for n in names if n.casefold() == label or n.casefold().endswith(f" ({label})")
        ]
        for name in hits:
            claims[name].append((i, len(hits)))
    for name, matches in claims.items():
        if len(matches) != 1 or matches[0][1] != 1:
            continue
        i = matches[0][0]
        d = Device.model_validate(items[i])
        if i in changes or d.maintenance or d.checks:
            continue
        d.options["ndiName"] = name
        d.checks = [CHECK]
        changes[i] = d
        next(r for r in report["rows"] if r["id"] == i).update(
            group="ready", changed=True, detail=f"{name} · Ankündigung ohne Videostream"
        )
