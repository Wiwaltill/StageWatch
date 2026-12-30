"""One-worker login and authorization boundary for HTTP and WebSocket clients."""

import asyncio
import hashlib
import secrets
import re
import time
from ipaddress import ip_address
from typing import Literal

from fastapi import Request, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from fastapi.exceptions import RequestValidationError

COOKIE = "sw_session"
PUBLIC = {"/api/session", "/api/setup", "/api/login", "/api/logout"}
READ = re.compile(
    r"/api/(?:system/(?:apps|\d+)|runs/\d+(?:/pdf)?|show/(?:timecode/\d+|midi)|widgets/\d+|history/\d+|health)"
)
OPERATE = re.compile(r"/api/(?:ack|ack-all|runs|mute|ops)/\d+")


class Credentials(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,48}$")
    password: str = Field(min_length=12, max_length=256)
    role: Literal["admin", "operator", "view"] = "view"


class Login(Credentials):
    remember: bool = False


REMEMBER_SECONDS = 30 * 86400


def prepare_sessions(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS remembered (token_hash BLOB PRIMARY KEY, "
        "name TEXT NOT NULL, expires INTEGER NOT NULL)"
    )
    db.execute("DELETE FROM remembered WHERE expires <= ?", (time.time(),))


def token_hash(key):
    return hashlib.sha256(key.encode()).digest()


def revoke(request):
    state = request.app.state
    key = request.cookies.get(COOKIE, "")
    state.sessions.pop(key, None)
    if key.startswith("r."):
        with state.db:
            state.db.execute("DELETE FROM remembered WHERE token_hash=?", (token_hash(key),))


def initialize(state):
    state.sessions = {}
    state.failures = {}
    state.hash_slots = None
    with state.db:
        prepare_sessions(state.db)
        state.db.execute(
            "CREATE TABLE IF NOT EXISTS accounts (name TEXT PRIMARY KEY, role TEXT NOT NULL, salt BLOB NOT NULL, digest BLOB NOT NULL)"
        )


def loopback(r):
    if r.scope.get("stagewatch.remote"):
        return False
    try:
        return bool(r.client and ip_address(r.client.host).is_loopback)
    except ValueError:
        return False


def allowed(r):
    try:
        host = r.url.hostname
        local = host == "localhost" or ip_address(host).is_loopback
        secure = r.url.scheme in ("https", "wss")
        if not secure and not r.scope.get("stagewatch.display") and not (loopback(r) and local):
            return False
        origin = r.headers.get("origin")
        return (
            not origin
            or origin == ("https://" if secure else "http://") + r.headers["host"]
        )
    except (ValueError, TypeError, KeyError):
        return False


def identity(r):
    if r.scope.get("stagewatch.display"):
        return None
    state = r.app.state
    key = r.cookies.get(COOKIE, "")
    if key.startswith("r."):
        row = state.db.execute(
            "SELECT name,role,expires FROM remembered JOIN accounts USING(name) "
            "WHERE token_hash=? AND expires>?", (token_hash(key), time.time())
        ).fetchone()
        return tuple(row) if row else None
    user = state.sessions.get(key)
    if user and user[2] > time.monotonic():
        return user
    state.sessions.pop(key, None)
    return None


def viewer(r):
    user = identity(r)
    if user:
        return user
    if r.scope.get("stagewatch.display") or (r.scope.get("stagewatch.remote") and r.scope["scheme"] in ("https", "wss")):
        return ("Gast", "view", None)
    return None


async def guard(request: Request, call_next):
    if not allowed(request):
        return JSONResponse({"detail": "Lokaler Zugriff oder HTTPS erforderlich"}, 403)
    if request.scope.get("stagewatch.display") and request.method not in ("GET", "HEAD"):
        return JSONResponse({"detail": "Nur Anzeige. Anmeldung über HTTPS erforderlich."}, 403)
    path = request.url.path
    if path.startswith("/api/") and path not in PUBLIC:
        user = viewer(request)
        if not user:
            return JSONResponse({"detail": "Anmeldung erforderlich"}, 401)
        request.state.name, request.state.role = user[:2]
        if user[1] != "admin" and not (
            request.method == "GET"
            and READ.fullmatch(path)
            or user[1] == "operator"
            and request.method == "POST"
            and OPERATE.fullmatch(path)
        ):
            return JSONResponse({"detail": "Keine Berechtigung"}, 403)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


async def digest(state, password, salt):
    if state.hash_slots is None:
        state.hash_slots = asyncio.Semaphore(2)
    async with state.hash_slots:
        return await asyncio.to_thread(
            hashlib.pbkdf2_hmac, "sha256", password.encode(), salt, 600000
        )


def install(app):
    app.middleware("http")(guard)
    state = app.state

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse(
            {
                "detail": (
                    "Eingaben prüfen. Konten benötigen 12–256 Zeichen im Passwort und einen einfachen Benutzernamen."
                    if request.url.path in PUBLIC | {"/api/users"}
                    else "Ungültige Eingabe"
                )
            },
            422,
        )

    def empty():
        return not state.db.execute("SELECT 1 FROM accounts").fetchone()

    @app.get("/api/session")
    async def session(request: Request):
        current = viewer(request)
        return {
            "setup": empty(),
            "guest": bool(current and current[2] is None),
            "remote": bool(request.scope.get("stagewatch.remote")),
            "loginPort": request.scope.get("stagewatch.display"),
            "local": loopback(request),
            "name": current[0] if current else None,
            "role": current[1] if current else None,
        }

    def issue(request, response, name, role, remember=False):
        now = time.monotonic()
        state.sessions = {k: v for k, v in state.sessions.items() if v[2] > now}
        revoke(request)
        key = secrets.token_urlsafe(32)
        if remember:
            key = "r." + key
            with state.db:
                state.db.execute("DELETE FROM remembered WHERE expires<=?", (time.time(),))
                state.db.execute(
                    "INSERT INTO remembered VALUES(?,?,?)",
                    (token_hash(key), name, int(time.time()) + REMEMBER_SECONDS),
                )
        else:
            state.sessions[key] = (name, role, now + 43200)
        response.set_cookie(
            COOKIE,
            key,
            max_age=REMEMBER_SECONDS if remember else None,
            secure=request.url.scheme == "https",
            httponly=True,
            samesite="strict",
        )
        return True

    @app.post("/api/setup")
    async def setup(data: Credentials, request: Request, response: Response):
        if not loopback(request) or not empty():
            raise HTTPException(403)
        salt = secrets.token_bytes(16)
        token = await digest(state, data.password, salt)
        if not empty():
            raise HTTPException(409)
        with state.db:
            state.db.execute(
                "INSERT INTO accounts VALUES(?,?,?,?)",
                (data.name, "admin", salt, token),
            )
        return issue(request, response, data.name, "admin")

    @app.post("/api/login")
    async def login(data: Login, request: Request, response: Response):
        address = request.client.host
        now = time.monotonic()
        attempts = state.failures[address] = [
            t for t in state.failures.get(address, []) if t > now - 60
        ]
        if len(attempts) >= 8:
            raise HTTPException(429, "Zu viele Versuche. Eine Minute warten.")
        attempts.append(now)

        def lookup():
            return state.db.execute(
                "SELECT salt,digest,role FROM accounts WHERE name=?", (data.name,)
            ).fetchone()

        row = lookup()
        token = await digest(
            state, data.password, row[0] if row else secrets.token_bytes(16)
        )
        if not row or not secrets.compare_digest(row[1], token) or row != lookup():
            raise HTTPException(401, "Anmeldung fehlgeschlagen")
        state.failures.pop(address, None)
        return issue(request, response, data.name, row[2], data.remember)

    @app.post("/api/logout")
    async def logout(request: Request, response: Response):
        revoke(request)
        response.delete_cookie(COOKIE)
        return True

    @app.get("/api/users")
    async def accounts():
        return [
            dict(row)
            for row in state.db.execute("SELECT name,role FROM accounts ORDER BY name")
        ]

    @app.post("/api/users")
    async def create(data: Credentials, request: Request):
        salt = secrets.token_bytes(16)
        token = await digest(state, data.password, salt)
        if not identity(request):
            raise HTTPException(403)
        with state.db:
            if not state.db.execute(
                "INSERT OR IGNORE INTO accounts VALUES(?,?,?,?)",
                (data.name, data.role, salt, token),
            ).rowcount:
                raise HTTPException(409, "Name bereits vergeben")
        return True

    @app.delete("/api/users/{name}")
    async def remove(name: str, request: Request):
        if name == request.state.name:
            raise HTTPException(400, "Eigenes Konto kann nicht entfernt werden")
        with state.db:
            state.db.execute("DELETE FROM remembered WHERE name=?", (name,))
            state.db.execute("DELETE FROM accounts WHERE name=?", (name,))
        state.sessions = {k: v for k, v in state.sessions.items() if v[0] != name}
        return True
