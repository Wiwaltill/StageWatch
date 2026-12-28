"""Resolve Elgato dock links from Companion's read-only location variables."""
import asyncio
import re
from collections import Counter, defaultdict
from ipaddress import IPv4Address

import httpx

from .inventory import parents


def elgato(row):
    return row.get("integrationType") == "elgato-stream-deck"


def dock(row):
    return elgato(row) and row.get("type") == "Elgato Stream Deck Network Dock"


async def locations(origin, rows):
    active = [r for r in rows if elgato(r) and r["isConnected"]]
    if not active or len(active) > 128:
        return {}
    keys = [r["id"].replace(":", "_") for r in active]
    if len(set(keys)) != len(keys) or not all(re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", k) for k in keys):
        return {}
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=2,
                                 limits=httpx.Limits(max_connections=4)) as client:
        async def get(key):
            response = await client.get(f"{origin}/api/variable/internal/surface_{key}_location/value")
            response.raise_for_status()
            value = response.text.strip()
            if value == "Local":
                return value
            address = IPv4Address(value)
            if address.is_unspecified or address.is_multicast or address.is_loopback:
                raise ValueError()
            return str(address)

        try:
            values = await asyncio.wait_for(asyncio.gather(*(get(k) for k in keys),
                                                            return_exceptions=True), 5)
        except TimeoutError:
            return {}
    # A missing dock location could make a shared address appear unique.
    if any(dock(r) and not isinstance(v, str) for r, v in zip(active, values)):
        return {}
    return {r["id"]: v for r, v in zip(active, values) if isinstance(v, str)}


def links(items, rows, locations):
    by_key = defaultdict(list)
    for i, d in items.items():
        if "Oberfläche" in d["checks"]:
            by_key[d["instance"]].append(i)
    docks = defaultdict(list)
    dock_ids = {i for i, d in items.items()
                if re.fullmatch(r"Elgato Network Dock [0-9]+", d["name"])}
    decks = {}
    for row in rows:
        key = row["id"]
        if not elgato(row):
            continue
        if dock(row):
            dock_ids.update(by_key[key])
        if not row["isConnected"] or key not in locations:
            continue
        address = locations[key]
        if dock(row):
            docks[address].append(key)
        elif str(row.get("type", "")).startswith("Elgato Stream Deck"):
            decks[key] = address
    counts = Counter(decks.values())
    for key, address in decks.items():
        if len(by_key[key]) != 1:
            continue
        i = by_key[key][0]
        if items[i]["maintenance"] or i in dock_ids:
            continue
        old = items[i]["dependencies"]
        deps = [j for j in old if j not in dock_ids]
        if address != "Local":
            if counts[address] != 1 or len(docks[address]) != 1:
                continue
            candidates = by_key[docks[address][0]]
            if len(candidates) != 1:
                continue
            target = candidates[0]
            if items[target]["host"] not in (None, address) or items[target]["maintenance"]:
                continue
            todo, seen = [target], set()
            while todo:
                j = todo.pop()
                if j not in seen and j in items:
                    seen.add(j)
                    todo.extend(parents(items[j]))
            if i in seen:
                continue
            deps.append(target)
        if set(deps) != set(old):
            yield i, deps
