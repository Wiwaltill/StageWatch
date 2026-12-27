import sqlite3
import time
from pathlib import Path

VERSION = 4


def backup(db, target):
    target = Path(target)
    target.touch(mode=0o600, exist_ok=False)
    copy = sqlite3.connect(target)
    try:
        db.backup(copy, pages=128)
        if copy.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise ValueError("Sicherungsprüfung fehlgeschlagen")
    finally:
        copy.close()


def migrate4(db):
    if db.execute("pragma user_version").fetchone()[0] >= 4:
        return
    with db:
        db.execute("BEGIN")
        if "mode" not in {r[1] for r in db.execute("pragma table_info(productions)")}:
            db.execute(
                "ALTER TABLE productions ADD COLUMN mode TEXT NOT NULL DEFAULT 'draft'"
            )
            db.execute("UPDATE productions SET mode='active' WHERE demo=1")
            if "production" in {
                r[1] for r in db.execute("pragma table_info(incidents)")
            }:
                db.execute(
                    "UPDATE incidents SET end=?,closure='Migration · Freigabe ausstehend' WHERE end IS NULL AND production IN (SELECT id FROM productions WHERE demo=0)",
                    (int(time.time()),),
                )
        db.execute(
            "CREATE TABLE IF NOT EXISTS preferences(pid INTEGER, section TEXT, value TEXT, PRIMARY KEY(pid,section), FOREIGN KEY(pid) REFERENCES productions(id) ON DELETE CASCADE)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,stamp INTEGER,pid INTEGER,action TEXT,actor TEXT)"
        )
        db.execute("PRAGMA user_version=4")
