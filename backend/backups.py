"""Consistent, private, per-database snapshots. No path or SQLite uploads."""

import asyncio
from contextlib import closing
import logging
from pathlib import Path
import re
import sqlite3
import time

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field
from . import schema, access


class Policy(BaseModel):
    hours: int = Field(24, ge=0, le=720)
    keep: int = Field(7, ge=1, le=100)


def initialize(state, path):
    state.path = Path(path).absolute()
    state.store = state.path.with_name(state.path.name + ".backups")
    state.saving = asyncio.Lock()
    state.backup_error = None
    with state.db:
        state.db.execute(
            "CREATE TABLE IF NOT EXISTS backup_policy(id INTEGER PRIMARY KEY, policy TEXT NOT NULL)"
        )


def policy(db):
    row = db.execute("SELECT policy FROM backup_policy WHERE id=1").fetchone()
    return Policy.model_validate_json(row[0]) if row else Policy()


def available(store):
    return sorted(
        (
            p
            for p in store.glob("*.sqlite")
            if re.fullmatch(r"(?:auto|manual|restore)-[0-9]+\.sqlite", p.name)
            and not p.is_symlink()
            and p.is_file()
        ),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def save(state, kind):
    store = state.store
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = store / f"{kind}-{time.time_ns()}.sqlite"
    tmp = target.with_suffix(".partial")
    with closing(sqlite3.connect(state.path.as_uri() + "?mode=ro", uri=True)) as src:
        schema.backup(src, tmp)
        tmp.rename(target)
        if kind == "auto":
            for old in [p for p in available(store) if p.name.startswith("auto-")][
                policy(src).keep :
            ]:
                old.unlink()
    return target.name


async def schedule(state):
    while True:
        await asyncio.sleep(60)
        try:
            async with state.saving:
                cfg = policy(state.db)
                recent = next(
                    (
                        p.stat().st_mtime
                        for p in available(state.store)
                        if p.name.startswith("auto-")
                    ),
                    0,
                )
                if cfg.hours and time.time() - recent >= cfg.hours * 3600:
                    await asyncio.to_thread(save, state, "auto")
                    state.backup_error = None
        except Exception as exc:
            state.backup_error = type(exc).__name__
            logging.error("Sicherung fehlgeschlagen: %s", state.backup_error)


def checked(state, filename, db):
    file = next((p for p in available(state.store) if p.name == filename), None)
    if not file:
        raise HTTPException(404, "Sicherung fehlt")
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as src:
        if (
            src.execute("PRAGMA user_version").fetchone()[0] != schema.VERSION
            or src.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or src.execute("PRAGMA foreign_key_check").fetchall()
        ):
            raise ValueError()
        if not src.execute(
            "SELECT count(*) FROM productions JOIN operations ON id=pid"
        ).fetchone()[0]:
            raise ValueError()
        src.execute("SELECT name FROM accounts")
        src.execute("SELECT policy FROM backup_policy")
        if db is not None:
            src.backup(db)


def install(app, changed):
    state = app.state

    @app.get("/api/backups")
    async def index():
        return dict(
            policy=policy(state.db),
            error=state.backup_error,
            files=[
                dict(name=p.name, size=p.stat().st_size, stamp=int(p.stat().st_mtime))
                for p in available(state.store)
            ],
        )

    @app.post("/api/backups/policy")
    async def settings(cfg: Policy):
        with state.db:
            state.db.execute(
                "INSERT OR REPLACE INTO backup_policy VALUES(1,?)",
                (cfg.model_dump_json(),),
            )
        return True

    @app.post("/api/backups")
    async def manual():
        async with state.saving:
            try:
                return await asyncio.to_thread(save, state, "manual")
            except (OSError, ValueError, sqlite3.Error):
                raise HTTPException(409, "Sicherung fehlgeschlagen")

    @app.post("/api/backups/{filename}/check")
    async def check(filename: str):
        try:
            await asyncio.to_thread(checked, state, filename, None)
        except (OSError, ValueError, sqlite3.Error):
            raise HTTPException(409, "Sicherung fehlerhaft oder inkompatibel")
        return True

    @app.post("/api/backups/{filename}/restore")
    async def restore(filename: str, body: dict, request: Request):
        if body.get("confirm") != filename or body.get("replace") is not True:
            raise HTTPException(400, "Bestätigung fehlt")
        async with state.saving:
            if not access.identity(request):
                raise HTTPException(403)
            try:
                # Quiesce the single worker for the final safety copy and atomic SQLite swap.
                with closing(sqlite3.connect(":memory:")) as stage:
                    checked(state, filename, stage)
                    with stage:
                        stage.execute(
                            "DELETE FROM preferences WHERE section='networkDiscovery'"
                        )
                        stage.execute("DROP TABLE IF EXISTS remembered")
                        access.prepare_sessions(stage)
                        stage.execute("DELETE FROM accounts")
                        stage.executemany(
                            "INSERT INTO accounts VALUES(?,?,?,?)",
                            state.db.execute("SELECT * FROM accounts"),
                        )
                        stage.execute(
                            "UPDATE productions SET mode='draft' WHERE demo=0"
                        )
                        stage.execute(
                            "UPDATE incidents SET end=?,closure='Wiederherstellung' WHERE end IS NULL",
                            (int(time.time()),),
                        )
                    safety = save(state, "restore")
                    stage.backup(state.db)
                    changed()
                for key in (
                    "sessions",
                    "values",
                    "pending",
                    "host_triggers",
                    "host_alarms",
                    "host_history",
                ):
                    getattr(state, key, {}).clear()
                state.round_id += 1
                return dict(safety=safety)
            except (OSError, ValueError, sqlite3.Error):
                raise HTTPException(
                    409,
                    "Wiederherstellung abgebrochen, Sicherung und Speicherplatz prüfen",
                )
