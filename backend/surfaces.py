"""Origin-pinned Companion GET access. No secrets in URLs, SQLite or process arguments."""
import asyncio
import ctypes as ct
from functools import lru_cache
import os
import re
import sys

import httpx
from fastapi import HTTPException


def keychain(origin, value=None):
    if sys.platform != "darwin":
        raise OSError("macOS")
    security = ct.CDLL("/System/Library/Frameworks/Security.framework/Security")
    core = ct.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    service = b"StageWatch Companion Surfaces"
    account = origin.encode()
    args = (len(service), service, len(account), account)
    item, data, size = ct.c_void_p(), ct.c_void_p(), ct.c_uint32()
    status = security.SecKeychainFindGenericPassword(
        None, *args, ct.byref(size), ct.byref(data), ct.byref(item)
    )
    if status == -25300:
        if value is None:
            return ""
        secret = value.encode()
        if security.SecKeychainAddGenericPassword(None, *args, len(secret), secret, None):
            raise OSError("Keychain")
        return value
    if status:
        raise OSError("Keychain")
    try:
        if value is None:
            return ct.string_at(data, size.value).decode()
        secret = value.encode()
        if security.SecKeychainItemModifyAttributesAndData(item, None, len(secret), secret):
            raise OSError("Keychain")
        return value
    finally:
        security.SecKeychainItemFreeContent(None, data)
        core.CFRelease(item)


@lru_cache(maxsize=32)
def stored(origin):
    if sys.platform == "darwin" and getattr(sys, "frozen", False) and not os.getenv("STAGEWATCH_SUPPORT"):
        try:
            return keychain(origin)
        except OSError:
            return ""
    return ""


async def credential(origin):
    token = await asyncio.to_thread(stored, origin)
    if not token and os.getenv("STAGEWATCH_COMPANION_ORIGIN") == origin:
        token = os.getenv("STAGEWATCH_SURFACE_TOKEN", "")
    return token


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
