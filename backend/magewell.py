"""Private, device-bound Pro Convert authentication. Never log the login URL."""

import asyncio
import hashlib
import json
import re
import time
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException as ApiError

from . import device_access, surfaces


@dataclass
class Session:
    host: str = ""
    sid: str = ""
    rejected: bool = False
    retry: float = 0


sessions: dict[str, Session] = {}


def origin(d):
    return device_access.origin("magewell", d)


def configure(d, body):
    key = origin(d)
    if (
        not key
        or d["host"] != body.get("host")
        or "Magewell" not in d["checks"]
        or d["options"].get("decoderVia") == "companion"
    ):
        raise ApiError(409, "Direkte Magewell-Prüfung und lokale IP prüfen.")
    action = body.get("action")
    if action in ("save", "forget"):
        secret = ""
        if action == "save":
            user, password = body.get("user"), body.get("password")
            if (
                not isinstance(user, str)
                or not re.fullmatch(r"[a-zA-Z0-9_]{3,12}", user)
                or not isinstance(password, str)
                or not 1 <= len(password) <= 32
            ):
                raise ApiError(400, "Benutzername und Passwort prüfen.")
            secret = (
                user
                + ":"
                + hashlib.md5(password.encode(), usedforsecurity=False).hexdigest()
            )
        surfaces.save_credential(key, secret)
        sessions.pop(key, None)
    elif action != "status":
        raise ApiError(400)
    return dict(
        saved=bool(surfaces.credential(key)),
        persistent=surfaces.private_folder() is not None,
    )


def read(host, sid="", login=None):
    connection = HTTPConnection(host, 80, timeout=2)
    query = "method=get-summary-info"
    if login:
        user, digest = login.split(":", 1)
        query = urlencode(dict(method="login", id=user, **{"pass": digest}))
    try:
        connection.request(
            "GET", "/mwapi?" + query, headers={"Cookie": "sid=" + sid} if sid else {}
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError()
        data = json.loads(response.read(1048577))
        cookie = SimpleCookie()
        if login:
            cookie.load(response.getheader("Set-Cookie", ""))
        return data, cookie["sid"].value if "sid" in cookie else ""
    except (OSError, HTTPException, CookieError) as exc:
        raise httpx.RequestError("Magewell") from None
    finally:
        connection.close()


async def summary(d, batch):
    key = origin(d)
    host = d["host"]
    secret = surfaces.credential(key) if key else ""
    if not secret:
        return (await batch.read(f"http://{host}/mwapi?method=get-summary-info")).json()
    async with batch.limit:
        if not await device_access.verified(d) or surfaces.credential(key) != secret:
            sessions.pop(key, None)
            raise httpx.RequestError("Magewell-Ziel nicht bestätigt")
        session = sessions.get(key)
        if not session or session.host != host:
            session = sessions[key] = Session(host=host)
        data, _ = await asyncio.to_thread(read, host, session.sid)
        if data.get("status") != 37 or sessions.get(key) is not session:
            return data
        session.sid = ""
        if session.rejected:
            return {"status": 36}
        if time.monotonic() < session.retry:
            return data
        session.retry = time.monotonic() + 60
        if not await device_access.verified(d) or sessions.get(key) is not session:
            return data
        result, sid = await asyncio.to_thread(read, host, "", secret)
        if result.get("status") == 36:
            session.rejected = True
            return {"status": 36}
        if (
            type(result.get("status")) is not int
            or result["status"] != 0
            or not re.fullmatch(r"[A-Za-z0-9_.=-]{1,256}", sid)
            or sessions.get(key) is not session
        ):
            return data
        session.sid = sid
        data, _ = await asyncio.to_thread(read, host, sid)
        if data.get("status") == 0:
            session.retry = 0
        return data
