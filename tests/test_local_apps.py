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


def test_schorsch_recording_and_phase(tmp_path, monkeypatch):
    import json
    import time
    from backend import schorsch, phases
    from backend.inventory import Device

    store = tmp_path / "paul-daten.json"
    monkeypatch.setattr(schorsch, "STORE", store)
    now = int(time.time())
    d = dict(Device(name=schorsch.NAME, kind="Lokale Anwendung", checks=["Mac-Prozess"],
                    trade="Audio", production=1).model_dump(), id=23)
    running = True
    monkeypatch.setattr(local_apps, "detect", lambda: {schorsch.NAME: {"running": running}})
    def probe():
        result = asyncio.run(Round(None).run("Mac-Prozess", d, {}))
        d["results"] = {"Mac-Prozess": result}
        return result["metrics"]

    assert "messprotokoll" not in probe()
    m = dict(status="laeuft", start=(now - 100)*1000, verlauf=[[90, 15, 20]])
    def save():
        store.write_text(json.dumps(dict(v=1, protokolle={"private": {"daten": {"messung": m}}})))

    save()
    assert probe()["letzterMesspunkt"] == now - 10
    rule = dict(key="messprotokoll")
    assert phases.measure(d, rule, now) is True
    assert phases.measure(d, rule, now + 60) is None
    plan = phases.defaults(True)
    for p in plan["phases"]:
        rules, _ = phases.resolve(d, p, plan, False)
        assert (rule in rules) == (p["base"] == 3)
    m["verlauf"] = [[10, 15, 20]]
    save()
    assert probe()["messprotokoll"] is False
    m["status"] = "fertig"
    save()
    assert probe()["Messung"] == "Keine laufende Messung"
    store.write_text("invalid")
    assert "messprotokoll" not in probe()
    running = False
    assert probe()["Prozess"] == "nicht gestartet"
