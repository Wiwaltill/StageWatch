"""Per-production, revision-checked dashboard preferences. No device I/O."""

import hashlib
import re
import time

from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

CHECKS = []
KINDS = (
    "Gesamtstatus",
    "Betriebsphase",
    "Aktive Störungen",
    "Kritische Fehler",
    "Recording",
    "Timecode",
    "CPU",
    "GPU",
    "Arbeitsspeicher",
    "Netzwerkdurchsatz",
    "Switchstatus",
    "Funkübersicht",
    "Gewerk",
    "Signalwege",
    "Systemcheck",
    "Show-Timer",
    "Gerät",
    "Messwert",
)


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Widget(Model):
    kind: str
    target: str = Field(default="", max_length=150)
    size: int = Field(default=1, ge=1, le=4)

    @model_validator(mode="after")
    def check_target(self):
        if self.kind not in KINDS:
            raise ValueError("Unbekanntes Widget")
        if self.kind in ("Gerät", "Messwert"):
            suffix = r":[^:\x00-\x1f]{1,125}" if self.kind == "Messwert" else ""
            if not re.fullmatch(r"[1-9][0-9]{0,18}" + suffix, self.target):
                raise ValueError("Gerät bzw. Messwert fehlt")
        elif self.kind == "Gewerk":
            if not 1 <= len(self.target) <= 50:
                raise ValueError("Gewerk fehlt")
        elif self.target:
            raise ValueError("Dieses Widget hat kein Ziel")
        return self


class Layout(Model):
    name: str = Field(default="Standard", min_length=1, max_length=50)
    widgets: list[Widget] = Field(default_factory=list, max_length=48)


class Settings(Model):
    active: str = Field(default="Standard", min_length=1, max_length=50)
    layouts: list[Layout] = Field(
        default_factory=lambda: [Layout()], min_length=1, max_length=16
    )
    locked: bool = False

    @model_validator(mode="after")
    def check_names(self):
        if not any(x.name == self.active for x in self.layouts) or len(
            {x.name.casefold() for x in self.layouts}
        ) != len(self.layouts):
            raise ValueError("Layout fehlt oder Name doppelt")
        return self


class Update(Model):
    settings: Settings
    revision: str = Field(pattern="^[0-9a-f]{64}$")


def revision(settings):
    return hashlib.sha256(settings.model_dump_json().encode()).hexdigest()


def read(db, pid):
    if not db.execute("SELECT id FROM productions WHERE id=?", (pid,)).fetchone():
        raise HTTPException(404, "Produktion fehlt")
    row = db.execute(
        "SELECT value FROM preferences WHERE pid=? AND section='dashboard'", (pid,)
    ).fetchone()
    settings = Settings.model_validate_json(row[0]) if row else Settings()
    return Update(settings=settings, revision=revision(settings))


def validate_devices(db, pid, settings):
    ids = {
        int(w.target.partition(":")[0])
        for layout in settings.layouts
        for w in layout.widgets
        if w.kind in ("Gerät", "Messwert")
    }
    if not ids:
        return
    actual = {
        r[0]
        for r in db.execute(
            "SELECT id FROM devices WHERE json_extract(config,'$.production')=?", (pid,)
        )
    }
    if ids - actual:
        raise HTTPException(
            400, "Ein Gerät fehlt in dieser Produktion. Betroffenes Widget entfernen."
        )


def install(app):
    @app.get("/api/widgets/{pid}")
    async def get(pid: int):
        return read(app.state.db, pid)

    @app.post("/api/widgets/{pid}")
    async def save(pid: int, body: Update, request: Request):
        if request.state.role != "admin":
            raise HTTPException(403, "Administratorrechte erforderlich")
        db = app.state.db
        with db:
            previous = read(db, pid)
            if body.revision != previous.revision:
                raise HTTPException(409, "Dashboard wurde geändert. Bitte neu laden.")
            settings = body.settings
            if previous.settings.locked:
                if settings != previous.settings.model_copy(update={"locked": False}):
                    raise HTTPException(
                        423, "Layout ist gesperrt. Zuerst separat entsperren."
                    )
                action = "dashboard.unlock"
            else:
                validate_devices(db, pid, settings)
                action = "dashboard.lock" if settings.locked else "dashboard.edit"
            db.execute(
                "INSERT INTO preferences(pid,section,value) VALUES(?,'dashboard',?) ON CONFLICT(pid,section) DO UPDATE SET value=excluded.value",
                (pid, settings.model_dump_json()),
            )
            db.execute(
                "INSERT INTO audit(stamp,pid,action,actor) VALUES(?,?,?,?)",
                (int(time.time()), pid, action, request.state.name),
            )
        return Update(settings=settings, revision=revision(settings))
