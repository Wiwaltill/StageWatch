"""Direct ATEM telemetry and recording assessment."""

import re
from functools import lru_cache

from .atem import read, reconcile

CHECKS = ["ATEM", "ATEM ISO"]


def seconds(value):
    match = re.fullmatch(r"(\d{1,3}):([0-5]\d):([0-5]\d)", str(value))
    if match:
        hours, minutes, seconds_part = map(int, match.groups())
        return 3600 * hours + minutes * 60 + seconds_part


@lru_cache(maxsize=256)
def observed(key):
    return {}


def recorder_status(m, options, previous):
    errors, warnings = [], []
    raw = m.get("remaining_time_seconds", "")
    remaining = int(raw) if re.fullmatch("[0-9]{1,9}", raw) else None
    if remaining is None:
        m.pop("remaining_time_seconds", None)
    elapsed = seconds(m.get("recording_time"))
    if elapsed is not None:
        m["recording_time_seconds"] = elapsed
    if m.get("recording") not in ("true", "false"):
        m["recording"] = "unknown"
    if remaining is not None:
        limit = options.get("minMinutes", "10") or "10"
        if not limit.isascii() or not limit.isdigit() or not 1 <= int(limit) <= 1440:
            warnings.append("Restzeitgrenze ungültig")
        elif remaining == 0:
            errors.append("Keine Restzeit gemeldet (0 s)")
        elif remaining < 60 * int(limit):
            warnings.append("Restaufnahmezeit knapp")
    for key, value, message in (
        ("disk_connected", "false", "SSD getrennt"),
        ("disk_error", "true", "Datenträgerfehler"),
        ("recording_error", "true", "Aufnahmefehler"),
    ):
        if m.get(key) == value:
            errors.append(message)
    volume = m.get("volume")
    expected = options.get("expectedVolume", "").strip()
    if volume is not None:
        if volume:
            previous["namedVolume"] = True
        if not volume and (previous.get("namedVolume") or expected):
            warnings.append("Volume nicht mehr gemeldet · SSD prüfen")
        elif expected and volume and volume != expected:
            warnings.append("Abweichendes Volume")
    if errors or warnings:
        m["Meldungen"] = errors + warnings
        return "error" if errors else "warning"
    # Recording alone says nothing about the health of individual files.
    return "unknown"


async def probe(name, d, c, batch):
    from .telemetry import sample

    iso = name == "ATEM ISO"
    try:
        metrics = await read(d["host"], iso)
    except OSError:
        metrics = None
    if metrics is None:
        return sample(comm="error", Hinweis="ATEM · keine vollständige Direktverbindung")
    operation = "unknown"
    if iso:
        key = (d["production"], d["id"], d["host"])
        operation = recorder_status(metrics, d.get("options", {}), observed(key))
    return sample(comm="ok", op=operation, **metrics)
