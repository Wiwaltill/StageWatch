"""Static adapter registry. Only code shipped with StageWatch can register."""

from . import switches, light_agent

from . import recording

from . import show

from . import video

from . import audio, iem

MODULES = [
    audio,
    iem,
    video,
    show,
    recording,
    switches,
    light_agent,
]
ADAPTERS = {name: mod for mod in MODULES for name in mod.CHECKS}


def reconcile(items):
    for module in MODULES:
        if hasattr(module, "reconcile"):
            module.reconcile(items)


def install(app):
    for module in MODULES:
        if hasattr(module, "install"):
            module.install(app)
