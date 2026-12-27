"""Read the existing Companion session. Never open ATEM or camera connections."""

import re
from functools import lru_cache

CHECKS = ["ATEM", "ATEM ISO"]
BUS = {"program": "pgm1_input", "preview": "pvw1_input"}
ISO = {
    "recording": "record_active",
    "recording_time": "record_duration_hms",
    "remaining_time_seconds": "record_remaining_seconds",
    "volume": "record_disk_volume",
}
# Only available through explicitly configured variable mappings, depending on module.
EXTRA = {
    "model",
    "format",
    "disk_connected",
    "disk_error",
    "recording_error",
    "free_bytes",
    "iso_enabled",
    "disk_status",
}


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
    # Companion 4.5 derives false from every non-Recording state, including
    # absent ATEM status. Do not satisfy a STOP expectation from this alone.
    if m.get("recording") not in ("true", "false") or (
        m["recording"] == "false" and remaining is None
    ):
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
    mapping = dict(BUS)
    if name == "ATEM":
        mapping.update(program2="pgm2_input", preview2="pvw2_input")
    else:
        mapping.update(ISO)
    mapping.update(
        {k: v for k, v in d.get("variables", {}).items() if k in mapping or k in EXTRA}
    )
    result = await batch.companion("Modul", dict(d, variables=mapping), c)
    m = result["metrics"]
    if result["communication"] != "ok":
        for key in mapping:
            m.pop(key, None)
        return result
    if name == "ATEM ISO":
        key = (
            d["production"],
            d["id"],
            c["companion"],
            c["companion_port"],
            d["instance"],
            mapping["volume"],
        )
        result["operation"] = recorder_status(m, d.get("options", {}), observed(key))
    return result
