"""Origin-pinned Companion GET access. No secrets in URLs, SQLite or process arguments."""
import asyncio
import re

import httpx
from fastapi import HTTPException

# Process lifetime only. Never read credentials from disk or the environment.
tokens: dict[str, str] = {}


def credential(origin):
    return tokens.get(origin, "")


async def read_list(origin, token):
    if not token or not re.fullmatch(r"[!-~]{1,2048}", token):
        raise HTTPException(400, "Companion-Lesetoken erforderlich")
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=3, follow_redirects=False) as client:
            response = await asyncio.wait_for(client.get(
                origin + "/api/v2/surfaces/v1", headers={"Authorization": "Bearer " + token}
            ), 4)
            response.raise_for_status()
            rows = response.json()["data"]
            if not isinstance(rows, list) or not all(
                isinstance(x, dict) and isinstance(x.get("id"), str)
                and isinstance(x.get("isConnected"), bool) for x in rows
            ):
                raise ValueError()
            return rows
    except (TimeoutError, httpx.HTTPError, KeyError, TypeError, ValueError):
        raise HTTPException(400, "Surface-Liste nicht verfügbar. Server und Leserecht prüfen.") from None


def model(label):
    text = re.sub(r"[^a-z0-9]", "", label.casefold()).removeprefix("elgato")
    text = text.removesuffix("usb").replace("mkii", "mk2").replace("mki", "mk1")
    return text if text.startswith("streamdeck") else ""


def matches(name, pool, items):
    wanted = model(name)
    if not wanted or sum(model(d["name"]) == wanted for d in items.values()) != 1:
        return []
    def candidates(row):
        return {model(row.get(k) or "") for k in ("name", "type") if isinstance(row.get(k), str)}
    hits = [x for x in pool if wanted in candidates(x)]
    return [x for x in hits if not any(
        model(d["name"]) in candidates(x) - {"", wanted}
        for d in items.values() if "Oberfläche" in d["checks"]
    )]
