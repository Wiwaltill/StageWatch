"""Local SNMPv3 SHA/authNoPriv credentials. Never include these in device exports."""

import base64
import re
import tempfile
from contextlib import contextmanager
from ipaddress import IPv4Address
from pathlib import Path

from fastapi import HTTPException

from . import surfaces


def key(d):
    try:
        host = IPv4Address(d["host"])
        if (
            not host.is_private
            or host.is_loopback
            or host.is_unspecified
            or host.is_reserved
        ):
            return None
        return f"snmpv3-sha:{d['production']}:{d['id']}:{host}"
    except (ValueError, KeyError):
        return None


def credentials(d):
    origin = key(d)
    if origin and (d.get("options", {}).get("snmpVersion") or "3") == "3":
        return surfaces.credential(origin)
    return ""


def validate(user, password):
    if not isinstance(user, str) or not re.fullmatch(r"[a-zA-Z0-9_.@-]{1,32}", user):
        raise HTTPException(400, "SNMP-Benutzername prüfen (1–32 Zeichen).")
    if not isinstance(password, str) or not re.fullmatch(r"[!-~]{8,255}", password):
        raise HTTPException(
            400, "8–255 druckbare ASCII-Zeichen ohne Leerzeichen erforderlich."
        )


def configure(d, body):
    origin = key(d)
    if not origin or d["host"] != body.get("host") or "M4250" not in d["checks"]:
        raise HTTPException(409, "Lokale Switch-IP und M4250-Prüfung prüfen.")
    action = body.get("action")
    if action == "save":
        if (
            body.get("level") != "authNoPriv"
            or (d["options"].get("snmpVersion") or "3") != "3"
        ):
            raise HTTPException(409, "SNMPv3 und SHA ohne Verschlüsselung auswählen.")
        user, password = body.get("user"), body.get("password")
        validate(user, password)
        encoded = base64.b64encode(password.encode("ascii")).decode("ascii")
        protocol = body.get("protocol", "SHA")
        if protocol not in ("SHA", "SHA512"):
            raise HTTPException(400, "Unbekanntes SNMPv3-Verfahren.")
        prefix = "SHA512:" if protocol == "SHA512" else ""
        surfaces.save_credential(origin, f"{prefix}{user}:{encoded}")
    elif action == "forget":
        surfaces.save_credential(origin, "")
    elif action != "status":
        raise HTTPException(400)
    token = surfaces.credential(origin)
    return dict(
        saved=bool(token),
        protocol="SHA512" if not token or token.count(":") == 2 else "SHA",
        persistent=surfaces.private_folder() is not None,
    )


@contextmanager
def temporary_profile(token):
    user, encoded = token.split(":", 1)
    password = base64.b64decode(encoded, validate=True).decode("ascii")
    validate(user, password)
    with tempfile.TemporaryDirectory(prefix="stagewatch-snmp-") as directory:
        folder = Path(directory)
        conf = folder / "snmp.conf"
        conf.touch(mode=0o600, exist_ok=False)
        conf.write_text(
            f"defSecurityName {user}\ndefAuthType SHA\ndefAuthPassphrase {password}\n",
            encoding="ascii",
        )
        yield folder
