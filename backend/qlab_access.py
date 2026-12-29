"""Local QLab credentials. Never include a passcode in a device or reading."""
import re
import time

from fastapi import HTTPException

from . import surfaces

# Populated only by the regular scheduler, never by opening the editor.
observed = {}


def origin(d):
    if d.get("host") != "127.0.0.1" or not {"production", "id"} <= d.keys():
        return None
    opts = d.get("options", {})
    number = opts.get("qlab_port") or "53000"
    if not re.fullmatch("[0-9]{1,5}", number) or not 1 <= int(number) <= 65535:
        return None
    return f"qlab:{d['production']}:{d['id']}:{int(number)}:{opts.get('qlab_workspace', '').strip()}"


def configure(d, body, active):
    key = origin(d)
    opts = d["options"]
    if (not key or "QLab OSC" not in d["checks"] or body.get("host") != d["host"]
            or body.get("port") != (opts.get("qlab_port") or "53000")
            or body.get("workspace") != opts.get("qlab_workspace", "")):
        raise HTTPException(409, "Lokale QLab-Adresse, Port und Workspace zuerst speichern.")
    uid, name, stamp = observed.get(key, ("", "", 0))
    if not active or d["maintenance"] or time.monotonic() - stamp > 30:
        uid = name = ""
    action = body.get("action")
    if action == "save":
        if not uid or uid != body.get("uid"):
            raise HTTPException(409, "Workspace nicht mehr eindeutig. Bitte neu laden.")
        code = body.get("passcode")
        if not isinstance(code, str) or not re.fullmatch("[0-9]{4}", code):
            raise HTTPException(400, "Vier Ziffern eingeben.")
        surfaces.save_credential(key, uid + ":" + code)
    elif action == "forget":
        surfaces.save_credential(key, "")
    elif action != "status":
        raise HTTPException(400)
    saved = surfaces.credential(key)
    paused = saved.startswith("paused:")
    bound = saved.removeprefix("paused:")
    return dict(saved=bool(saved), rejected=saved == "denied",
                unconfirmed=paused or saved == "rejected",
                mismatch=bool(uid and ":" in bound and not bound.startswith(uid + ":")),
                uid=uid, name=name, persistent=surfaces.private_folder() is not None)
