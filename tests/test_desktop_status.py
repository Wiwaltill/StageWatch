"""Private desktop pulse tests use synthetic inventory and in-memory readings only."""

import json
import sqlite3
import time
from types import SimpleNamespace

import pytest

from backend import desktop_status, main, phases
from backend.inventory import Device
from backend.telemetry import sample
from macos.server import check_database


@pytest.fixture
def state(monkeypatch, tmp_path):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "isolated.sqlite"))
    db = sqlite3.connect(":memory:")
    try:
        main.initialize(db)
        db.execute("INSERT INTO productions(name,mode) VALUES('Probe','active')")
        main.initialize(db)
        for pid in (1, 2):
            plan = phases.load(db, pid)["plan"]
            plan["phases"][3]["sound"] = True
            db.execute(
                "UPDATE operations SET active='3',plan=? WHERE pid=?",
                (json.dumps(plan), pid),
            )
        yield SimpleNamespace(db=db, values={})
    finally:
        db.close()


def add_device(state, check="Sony", **options):
    device = Device(
        name="Nur intern",
        trade="Video",
        production=2,
        checks=[check],
        instance="Privat",
        **options,
    )
    return state.db.execute(
        "INSERT INTO devices(config) VALUES(?)", (device.model_dump_json(),)
    ).lastrowid


def incident(state, device, level="critical", pid=2, ack=None, mute=None, end=None):
    return state.db.execute(
        """INSERT INTO incidents(production,device,name,reason,level,start,ack,mute,end)
           VALUES(?,?, 'Nur intern', 'Interner Fehlertext',?,1,?,?,?)""",
        (pid, device, level, ack, mute, end),
    ).lastrowid


def test_recording_uses_current_evidence_and_phase_requirements(state):
    now = int(time.time())
    for check, changes in (
        ("Sony", {}),
        ("ATEM ISO", {}),
        ("Sony", {"age": 31}),
        ("Sony", {"age": -3600}),
        ("Sony", {"communication": "error"}),
        ("Sony", {"connected": "false"}),
        ("Sony", {"recording_pending": "true"}),
        ("Sony", {"recording": "false"}),
        ("Sony", {"maintenance": True}),
    ):
        key = add_device(state, check, maintenance=changes.pop("maintenance", False))
        values = {"connected": "true", "recording": "true"}
        reading = sample("ok", changes.pop("communication", "ok"), "ok")
        reading["stamp"] = now - changes.pop("age", 0)
        reading["metrics"] = {**values, **changes}
        state.values[key] = ({check: reading}, now, now)
    add_device(state, "ATEM ISO")  # no reading yet
    add_device(state, "Ping")
    before = state.db.total_changes
    summary = desktop_status.snapshot(state)["productions"][0]
    assert state.db.total_changes == before
    assert summary["total"] == 11
    assert summary["required"] == 10 and summary["recording"] == 2
    assert summary["errors"] == 0 and summary["incomplete"]
    assert summary["phase"] == "Show"
    state.db.execute("UPDATE operations SET active='0' WHERE pid=2")
    summary = desktop_status.snapshot(state)["productions"][0]
    assert summary["required"] == summary["recording"] == 0


def test_native_alerts_respect_ack_mute_visibility_and_phase(state):
    key = add_device(state, "Ping")
    only_errors = add_device(state, alerts="error")
    hidden = add_device(state, alerts="off")
    incident(state, key, ack=1)
    incident(state, key, end=2)
    incident(state, key, mute=int(time.time()) + 600)
    incident(state, hidden)
    incident(state, only_errors, "warning")
    incident(state, 1, pid=1)  # demo must never compete with real alerts
    error = incident(state, only_errors, "error")
    critical = incident(state, -501, mute=1)  # system alert, mute expired
    info = incident(state, key, "info")
    pulse = desktop_status.snapshot(state)
    summary = pulse["productions"][0]
    assert summary["critical"] == 4 and summary["firstCritical"] == critical
    assert summary["incidentLevel"] == "critical"
    assert summary["alerts"] == [
        dict(id=critical, level="critical"),
        dict(id=error, level="error"),
    ]
    assert pulse["audible"] == [dict(id=info, level="info"), *summary["alerts"]]
    state.db.execute("UPDATE operations SET active='1' WHERE pid=2")
    assert desktop_status.snapshot(state)["audible"] == []
    state.db.execute("UPDATE incidents SET level='critical' WHERE id=?", (error,))
    assert desktop_status.snapshot(state)["productions"][0]["critical"] == 5
    issues = summary["issues"]
    assert [i["level"] for i in issues] == ["critical"] * 4 + ["error", "warning"]
    assert issues[0]["name"] == "System"
    assert issues[-1]["name"] == "Nur intern"
    assert sum(i["acknowledged"] for i in issues) == 1
    assert "Nur intern" not in json.dumps(pulse["audible"] + summary["alerts"])
    assert set(pulse) == {"productions", "audible", "wake", "lightWake"}
    assert all(
        private not in json.dumps(pulse)
        for private in ("Interner Fehlertext", "Privat")
    )


@pytest.mark.parametrize("mode", ["draft", "paused", "archived"])
def test_idle_production_does_not_confirm_readings(state, mode):
    key = add_device(state)
    reading = sample("ok", "ok", "ok", recording="true", connected="true")
    state.values[key] = ({"Sony": reading}, 1, 1)
    incident(state, key)
    demo = incident(state, 1, pid=1)
    state.db.execute("UPDATE productions SET mode=? WHERE id=2", (mode,))
    state.db.execute("UPDATE operations SET scene=5 WHERE pid=1")
    pulse = desktop_status.snapshot(state)
    idle, simulated = pulse["productions"]
    assert idle["mode"] == mode and idle["total"] == 1
    assert idle["online"] == idle["critical"] == idle["recording"] == 0
    assert idle["alerts"] == []
    assert simulated["demo"]
    assert simulated["recording"] == simulated["required"] == len(phases.DEMO_RECORDERS)
    assert pulse["audible"] == [dict(id=demo, level="critical")]


def test_startup_database_check_preserves_existing_store(tmp_path):
    store = tmp_path / "probe #1.sqlite"
    check_database(store)
    assert not store.exists()
    db = sqlite3.connect(store)
    main.initialize(db)
    db.close()
    original = store.read_bytes()
    check_database(store)
    assert store.read_bytes() == original
    invalid = b"invalid" * 100
    store.write_bytes(invalid)
    with pytest.raises(SystemExit) as result:
        check_database(store)
    assert result.value.code == 79
    assert store.read_bytes() == invalid


def test_online_same_snapshot_for_menu_and_dashboard(state, monkeypatch):
    now = int(time.time())
    for check, reading in [
        ("Mac-Prozess", sample(Prozess="läuft")),
        ("Modul", sample("ok", "ok")),
        ("ATEM", sample("ok", "ok")),
        ("NDI-Quelle", sample(announced=True)),
        ("Oberfläche", sample("ok", "ok")),
        ("Ping", sample("ok")),
        ("TCP", sample("ok", "ok")),
        ("Sony", sample("ok", "ok", "warning")),
        ("Sony", sample("ok", "ok", "error")),
    ]:
        key = add_device(state, check)
        state.values[key] = ({check: reading}, now, now)
    state.discovery = {}
    state.subnets = []
    monkeypatch.setattr(main.app, "state", state)
    menu = desktop_status.snapshot(state)["productions"][0]
    rows = [d for d in main.snapshot(False)["devices"] if d["production"] == 2]
    assert menu["online"] == sum(d["dashboardOnline"] for d in rows) == 5
    assert menu["total"] == len(rows) == 9
    assert menu["errors"] == menu["warnings"] == 0
    assert rows[0]["status"] == "unknown"


def test_online_router_exception_and_freshness():
    from backend.online import dashboard_online
    d = dict(status="unknown", maintenance=False, stale=False, checks=["Ping"],
             kind="Netzwerkgerät", name="Swissonic Stage Router 2 MKII",
             results={"Ping": dict(stamp=100, network="ok")})
    assert dashboard_online(d, 130)
    assert not dashboard_online(d, 131)
    assert not dashboard_online(d, 99)
    for change in (dict(name="Dock"), dict(checks=["Ping", "TCP"]), dict(outage=True),
                   dict(maintenance=True), dict(stale=True), dict(status="warning")):
        assert not dashboard_online(dict(d, **change), 101)


def test_setup_uses_phase_incidents_instead_of_raw_errors(state):
    state.db.execute("UPDATE operations SET active='0' WHERE pid=2")
    key = add_device(state, "Ping")
    now = int(time.time())
    state.values[key] = ({"Ping": sample("error")}, now, None)
    incident(state, key, "info")
    def current():
        return desktop_status.snapshot(state)["productions"][0]
    summary = current()
    assert summary["online"] == 0 and not summary["incomplete"]
    assert summary["errors"] == summary["warnings"] == 0
    state.db.execute("UPDATE incidents SET level='warning',ack=1")
    assert current()["warnings"] == 1
    assert current()["issues"][0]["acknowledged"]
    state.db.execute("UPDATE incidents SET level='error'")
    assert current()["errors"] == 1 and current()["warnings"] == 0
    state.db.execute("UPDATE incidents SET end=2")
    assert current()["errors"] == 0 and not current()["issues"]


def test_wake_includes_exit_ignores_demo_and_drafts(state):
    for base in range(7):
        state.db.execute("UPDATE operations SET active=? WHERE pid=2", (str(base),))
        assert desktop_status.snapshot(state)["wake"] == (base in (2, 3, 4, 5))
    state.db.execute("UPDATE operations SET active='5' WHERE pid=2")
    state.db.execute("UPDATE productions SET mode='draft' WHERE id=2")
    assert desktop_status.snapshot(state)["wake"] is False


def test_lacp_warning_reaches_menu_and_audio(state):
    from backend import lacp

    reason = "LACP bond0 · Redundanz verloren (1/2) · en7 inaktiv"
    lacp.update(state.db, {2}, ("warning", reason), int(time.time()))
    pulse = desktop_status.snapshot(state)
    issue = pulse["productions"][0]["issues"][0]
    assert issue["name"] == "Mac · LACP" and issue["reason"] == reason
    assert pulse["audible"][0]["level"] == "warning"
    assert desktop_status._reason("LACP bond0 · fremde Daten") != "LACP bond0 · fremde Daten"
