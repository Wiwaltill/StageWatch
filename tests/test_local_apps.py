import asyncio
from backend import local_apps
from backend.telemetry import Round, enabled


def test_process_without_operating_claim(monkeypatch):
    monkeypatch.setattr(local_apps, "detect", lambda: {"QLab": {"running": True}})
    device = dict(name="QLab", kind="Lokale Anwendung")
    result = asyncio.run(Round(None).run("Mac-Prozess", device, {}))
    assert result["metrics"]["Prozess"] == "läuft"
    assert result["operation"] == result["communication"] == "unknown"
    assert not enabled("Mac-Prozess", dict(device, name="grandMA3 onPC"), {})
