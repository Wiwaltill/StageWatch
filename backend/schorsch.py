"""Read only Schorsch's persisted measurement times, never the sound interface."""
import json
import math
import os
import stat
import time
from functools import lru_cache
from pathlib import Path

NAME = "Schallpegel Schorsch"
STORE = Path.home() / "Library/Application Support" / NAME / "paul-daten.json"
MAX_BYTES = 16 * 1024 * 1024
# Schorsch saves after >30 seconds at the next completed ten-second block.
MAX_AGE = 75


@lru_cache(maxsize=1)
def _read(path, inode, modified, size):
    if not 0 < size <= MAX_BYTES:
        raise ValueError
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError
        data = json.loads(f.read(size + 1))
    if data["v"] != 1 or not isinstance(data["protokolle"], dict):
        raise ValueError
    latest = None
    opened = False
    for protocol in data["protokolle"].values():
        m = protocol["daten"].get("messung")
        if not m or m.get("status") != "laeuft" or m.get("ende"):
            continue
        opened = True
        if not m.get("verlauf"):
            continue
        point = m["verlauf"][-1]
        if (not isinstance(point, list) or len(point) < 3 or type(m["start"]) is not int
                or type(point[0]) is not int or point[0] < 0
                or any(type(x) not in (int, float) or not math.isfinite(x) for x in point[1:3])):
            continue
        stamp = m["start"] / 1000 + point[0]
        if stamp <= modified / 1e9 + 2:
            latest = max(latest or 0, stamp)
    return opened, latest


def recording():
    try:
        info = STORE.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError
        opened, latest = _read(STORE, info.st_ino, info.st_mtime_ns, info.st_size)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return dict(Messung="Protokoll nicht lesbar")
    if not opened:
        return dict(Messung="Keine laufende Messung", messprotokoll=False)
    if latest is None or latest > time.time():
        return dict(Messung="Kein bestätigter Messpunkt")
    fresh = time.time() - latest <= MAX_AGE
    return dict(Messung="Aktuelle Messpunkte" if fresh else "Messpunkte veraltet",
                messprotokoll=fresh, letzterMesspunkt=int(latest))
