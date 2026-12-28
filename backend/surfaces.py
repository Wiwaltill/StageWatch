"""Origin-pinned Companion GET access. No secrets in URLs, SQLite or process arguments."""
import asyncio
import re
import hashlib
import os
import stat
import tempfile
from pathlib import Path

import httpx
from fastapi import HTTPException

tokens: dict[str, str] = {}


def private_folder():
    support = Path.home() / "Library/Application Support"
    if os.getenv("STAGEWATCH_DB") == str(support / "StageWatch/stagewatch.sqlite"):
        return support / "StageWatch-Credentials"
    return None


def check_private(info, mode):
    if info.st_uid != os.getuid() or info.st_mode != mode:
        raise PermissionError()


def key_path(folder, origin):
    check_private(folder.lstat(), stat.S_IFDIR | 0o700)
    return folder / (hashlib.sha256(origin.encode()).hexdigest() + ".conf")


def credential(origin):
    folder = private_folder()
    if folder is None:
        return tokens.get(origin, "")
    try:
        path = key_path(folder, origin)
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
            info = os.fstat(f.fileno())
            check_private(info, stat.S_IFREG | 0o600)
            if info.st_nlink != 1:
                return ""
            token = f.read(2049).decode("ascii")
            return token if re.fullmatch(r"[!-~]{1,2048}", token) else ""
    except (OSError, UnicodeError):
        return ""


def save_credential(origin, token):
    folder = private_folder()
    if folder is None:
        if token:
            tokens[origin] = token
        else:
            tokens.pop(origin, None)
        return
    try:
        folder.mkdir(mode=0o700, exist_ok=True)
        path = key_path(folder, origin)
        if not token:
            path.unlink(missing_ok=True)
            return
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            try:
                f.write(token.encode("ascii"))
                f.flush()
                os.fsync(f.fileno())
                os.replace(f.name, path)
            finally:
                Path(f.name).unlink(missing_ok=True)
    except OSError:
        raise HTTPException(500, "Lokale Schlüsseldatei und Zugriffsrechte prüfen.") from None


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
    if text == "streamdeckmk2scissor":
        return "streamdeckmk2scissorkeys"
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
