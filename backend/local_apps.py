"""Only the named production apps on the server Mac, never arbitrary processes."""

import plistlib
import re
from pathlib import Path

import psutil

from . import schorsch

APPS = {
    schorsch.NAME: (schorsch.NAME,),
    "Wireless Workbench": (
        "Wireless Workbench",
        "Wireless Workbench 6",
        "Wireless Workbench 7",
    ),
    "Super Timecode Converter": ("Super Timecode Converter", "SuperTimeCode Converter"),
    "Multiview": ("Multiview", "NDIMultiview", "NDI-Multiview", "NDI Multiview"),
    "QLab": ("QLab",),
    "Bitfocus Companion": ("Companion", "Bitfocus Companion"),
    "Show-Timer": ("Show-Timer", "ShowTimer", "Show Timer"),
}


def key(value):
    return re.sub(r"[\s_-]", "", value.casefold())


def canonical(name):
    label = key(name)
    return next(
        (app for app, aliases in APPS.items() if any(key(a) == label for a in aliases)),
        None,
    )


def app_label(name):
    return "Multiview" if canonical(name) == "Multiview" else name


def running():
    return {
        key(p.info["name"]) for p in psutil.process_iter(["name"]) if p.info["name"]
    }


def detect():
    try:
        active = running()
    except (OSError, psutil.Error):
        return {}
    found = {}
    for name, aliases in APPS.items():
        executables = set(aliases)
        installed = False
        for root in (Path("/Applications"), Path.home() / "Applications"):
            for alias in aliases:
                try:
                    info = plistlib.loads(
                        (root / (alias + ".app") / "Contents/Info.plist").read_bytes()
                    )
                    executable = info.get("CFBundleExecutable")
                    if isinstance(executable, str) and executable:
                        executables.add(executable)
                        installed = True
                except (OSError, ValueError, plistlib.InvalidFileException):
                    continue
        matches = [x for x in sorted(executables) if key(x) in active]
        if installed or matches:
            found[name] = dict(
                running=bool(matches), executable=matches[0] if matches else ""
            )
    return found
