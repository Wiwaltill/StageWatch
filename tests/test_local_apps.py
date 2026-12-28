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


def test_multiview_process_and_legacy_labels(monkeypatch):
    from backend.system_metrics import Settings, ALIASES

    monkeypatch.setattr(local_apps, "running", lambda: {"ndimultiview"})
    assert local_apps.detect()["Multiview"]["running"]
    for name in ("Multiview", "NDIMultiview", "NDI-Multiview", "NDI Multiview"):
        d = dict(name=name, kind="Lokale Anwendung")
        assert enabled("Mac-Prozess", d, {})
        assert asyncio.run(Round(None).run("Mac-Prozess", d, {}))["metrics"]["Prozess"] == "läuft"
        assert name.casefold() in ALIASES["Multiview"]
    assert Settings(apps=["NDI-Multiview", "Multiview"]).apps == ["Multiview"]
    assert not enabled("Mac-Prozess", dict(name="NDI · NDI-Multiview", kind="Netzwerkstream"), {})
