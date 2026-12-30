"""Strict, non-executable MA event vocabulary. No terminal text enters the API."""
import json
import re

STAMP = r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d "
FIELDS = {
    "session": r"[\w .()\-]{1,64}",
    "login": "in|out",
    "parameters": r"[0-9]{1,7}",
    "key": "starter|connected|disconnected",
    "show": "No show|Show loading|Show loaded|Show saving",
    "jump": r"[0-9]{1,3} [0-9]{1,6}",
    "lua": "error",
    "network": "error",
    "loss": "lost",
}


def decode(raw):
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.get("monitor") not in ("waiting", "missing", "received", "off"):
        return None
    if data["monitor"] != "received" and len(data) != 1:
        return None
    for key, value in data.items():
        if key == "monitor":
            continue
        if key not in FIELDS or not isinstance(value, str) or not re.fullmatch(
            STAMP + "(?:" + FIELDS[key] + ")", value
        ):
            return None
    return data
