"""Local macOS LACP supervision. Only aggregate state enters the incident log."""

import asyncio
import logging
import plistlib
import re
import socket
import subprocess
import sys
import time

from .system_metrics import active_ids

DEVICE = -509
# IEEE 802.1AX synchronization, collecting and distributing.
FORWARDING = 0x38
UNKNOWN = ("warning", "LACP bond0 · Status nicht lesbar")
DOWN = ("critical", "LACP bond0 · Keine aktive Leitung")


def evaluate(output):
    if not re.search(r"bond mode: lacp\b", output):
        return UNKNOWN
    header = re.search(r"bond key: .*?interfaces: (.*)", output)
    if not header:
        return UNKNOWN
    members = dict(re.findall(r"(en\d+) \((\w+)\)", header[1]))
    if not members:
        return UNKNOWN
    active = set()
    for name, selection in members.items():
        if selection != "selected":
            if selection not in ("unselected", "standby"):
                return UNKNOWN
            continue
        line = re.search(rf"bond interface: {name} (.*)", output)
        flags = re.findall(r"state: (0x[0-9a-fA-F]+)", line[1]) if line else []
        if len(flags) != 2:
            return UNKNOWN
        if all(int(value, 16) & FORWARDING == FORWARDING for value in flags):
            active.add(name)
    if not active:
        return DOWN
    expected = max(2, len(members))
    if len(active) < expected:
        missing = ", ".join(sorted(members.keys() - active))
        detail = f" · {missing} inaktiv" if missing else ""
        return "warning", f"LACP bond0 · Redundanz verloren ({len(active)}/{expected}){detail}"
    return None


def read():
    result = subprocess.run(
        ["/sbin/ifconfig", "-b", "bond0"], capture_output=True,
        text=True, timeout=0.8, check=True,
    )
    return evaluate(result.stdout)


def update(db, targets, finding, now):
    rows = db.execute(
        "SELECT id,production,level,reason FROM incidents WHERE device=? AND end IS NULL",
        (DEVICE,),
    ).fetchall()
    pending = set(targets)
    for iid, pid, level, reason in rows:
        if pid not in targets:
            closure = "Überwachung pausiert"
        elif finding == (level, reason) or (finding == UNKNOWN and level == "critical"):
            pending.discard(pid)
            continue
        else:
            closure = "LACP-Status geändert" if finding else "LACP-Redundanz wiederhergestellt"
        db.execute("UPDATE incidents SET end=?,closure=? WHERE id=?", (now, closure, iid))
    if finding:
        for pid in pending:
            db.execute(
                "INSERT INTO incidents(production,device,name,level,reason,start,phase) "
                "VALUES(?,?,?,?,?,?,?)",
                (pid, DEVICE, "Mac · LACP", *finding, now, "System"),
            )


def configured():
    # A missing aggregate at server startup is different from a Mac without LACP.
    try:
        with open("/Library/Preferences/SystemConfiguration/preferences.plist", "rb") as f:
            bonds = plistlib.load(f).get("VirtualNetworkInterfaces", {}).get("Bond", {})
        return len(bonds.get("bond0", {}).get("Interfaces", [])) >= 2
    except (OSError, ValueError, plistlib.InvalidFileException, AttributeError, TypeError):
        return False


async def monitor(state):
    if sys.platform != "darwin":
        return
    seen = await asyncio.to_thread(configured)
    while True:
        start = time.monotonic()
        try:
            db = state.db
            targets = active_ids(db)
            finding = UNKNOWN
            if targets:
                present = any(name == "bond0" for _, name in socket.if_nameindex())
                if present:
                    seen = True
                    try:
                        finding = await asyncio.to_thread(read)
                    except (OSError, subprocess.SubprocessError, UnicodeError):
                        finding = UNKNOWN
                elif seen:
                    finding = DOWN
            if db is state.db:
                with db:
                    if not targets or seen:
                        update(db, targets & active_ids(db), finding, int(time.time()))
        except Exception:
            logging.exception("LACP-Prüfung fehlgeschlagen")
        await asyncio.sleep(max(0.1, 1 - (time.monotonic() - start)))
