"""Failures with synthetic data, temporary SQLite, no device or LAN access."""

import asyncio
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import httpx
import pytest

from backend import access, audio, main, phases, show, system_metrics, telemetry, video
from backend.inventory import Device
from tests.client import TestClient


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    """Drive telemetry and alarm evaluation manually, avoiding wall-clock races."""
    path = tmp_path / "isolated.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))

    async def idle(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(main, "monitor", idle)
    monkeypatch.setattr(main, "tick", idle)
    monkeypatch.setattr(system_metrics, "monitor", idle)
    with TestClient(main.app) as c, closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        yield c, db


def demo(c, rev, action, **kw):
    return c.post("/api/ops/1", json=dict(rev=rev, action=action, **kw))


def open_failure(c, db):
    demo(c, 0, "scene", scene=7).raise_for_status()
    demo(c, 1, "switch", target="1", confirm=True).raise_for_status()
    return db.execute(
        "SELECT id FROM incidents WHERE name='Core Switch' AND end IS NULL"
    ).fetchone()[0]


def test_ack_all_includes_information_and_dependent_failures(isolated):
    client, db = isolated
    with db:
        db.executemany(
            "INSERT INTO incidents(production,name,level,reason,start,end,ack) VALUES(1,?,?,?,1,?,?)",
            [
                ("QLab", "error", "Betrieb", None, None),
                ("NDI · QLab 1", "info", "Folgefehler", None, None),
                ("NDI · QLab 2", "info", "Folgefehler", None, None),
                ("Hinweis", "info", "Netzwerk", None, None),
                ("Alt", "warning", "Netzwerk", 2, None),
                ("Bestätigt", "error", "Betrieb", None, 3),
            ],
        )
    ids = [row[0] for row in db.execute("SELECT id FROM incidents WHERE start=1")]
    client.post("/api/ack-all/1", json=dict(ids=ids)).raise_for_status()
    stamps = dict(db.execute("SELECT name,ack FROM incidents WHERE start=1"))
    assert stamps["QLab"] and stamps["QLab"] == stamps["NDI · QLab 1"] == stamps["NDI · QLab 2"]
    assert stamps["Hinweis"] and stamps["Alt"] is None and stamps["Bestätigt"] == 3


def test_simultaneous_operators_ack_exactly_once(isolated):
    client, db = isolated
    incident = open_failure(client, db)
    tokens = []
    for name in ("FOH", "Stage"):
        credentials = dict(name=name, password=TestClient.password, role="operator")
        client.post("/api/users", json=credentials).raise_for_status()
    for name in ("FOH", "Stage"):
        # A fresh cookie jar represents another browser. Reusing the cookie
        # would intentionally replace the first operator's login on this client.
        client.cookies.clear()
        client.post(
            "/api/login", json=dict(name=name, password=TestClient.password)
        ).raise_for_status()
        tokens.append(client.cookies[access.COOKIE])
    assert tokens[0] != tokens[1]
    gate = Barrier(2)

    def acknowledge(token):
        gate.wait(timeout=5)
        return client.post(
            f"/api/ack/{incident}", headers={"cookie": access.COOKIE + "=" + token}
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(acknowledge, tokens))
    assert statuses == [200, 200]
    acknowledgments = db.execute(
        "SELECT id,ack FROM incidents WHERE ack IS NOT NULL"
    ).fetchall()
    assert (
        len(acknowledgments) == 1
        and acknowledgments[0][0] == incident
        and acknowledgments[0][1]
    )
    with db:
        db.execute("UPDATE incidents SET ack=123 WHERE id=?", (incident,))
    client.post(f"/api/ack/{incident}").raise_for_status()
    assert db.execute("SELECT ack FROM incidents WHERE id=?", (incident,)).fetchone()[0] == 123
    # A stale group acknowledgment must not touch the new alarm on another object.
    client.post("/api/ack-all/1", json=dict(ids=[incident])).raise_for_status()
    assert (
        db.execute("SELECT count(*) FROM incidents WHERE ack IS NOT NULL").fetchone()[0]
        == 1
    )


def test_switch_failure_phase_change_and_client_resume(isolated):
    c, db = isolated
    first = open_failure(c, db)
    with c.websocket_connect("/ws?v=3") as stream:
        snapshot = stream.receive_json()
        parent = next(x for x in snapshot["devices"] if x["name"] == "Core Switch")
        children = [x for x in snapshot["devices"] if "Core Switch" in x["blocked"]]
        assert parent["status"] == "error" and len(children) == 3
        assert all(x["assessment"]["state"] == "Folgefehler" for x in children)
    # While client A is offline, another client acknowledges and changes phase.
    c.post(f"/api/ack/{first}").raise_for_status()
    demo(c, 2, "switch", target="6", confirm=True).raise_for_status()
    old = db.execute("SELECT * FROM incidents WHERE id=?", (first,)).fetchone()
    assert old["end"] and old["ack"] and "Abbau" in old["closure"]
    assert demo(c, 2, "switch", target="3", confirm=True).status_code == 400
    for rev, target in enumerate(("3", "4", "3", "4", "3", "4", "3"), 3):
        demo(c, rev, "switch", target=target, confirm=True).raise_for_status()
    with c.websocket_connect("/ws?v=3") as resumed:
        full = resumed.receive_json()
        assert "devices" in full and "incidents" in full
        ops = full["productions"][0]["ops"]
        assert ops["active"] == "3" and ops["rev"] == 10
        past = next(x for x in full["incidents"] if x["id"] == first)
        assert past["ack"] == old["ack"] and past["end"] == old["end"]
    assert not db.execute(
        "SELECT device FROM incidents WHERE end IS NULL GROUP BY device HAVING count(*)>1"
    ).fetchall()


def test_runtime_target_edit_invalidates_old_data(isolated):
    c, db = isolated
    pid = c.post("/api/productions", json={"name": "Synthetischer Aufbau"}).json()
    item = dict(
        name="Switch",
        production=pid,
        trade="Netzwerk",
        host="192.0.2.1",
        checks=["Ping"],
    )
    did = c.post("/api/devices", json=item).json()
    c.post(f"/api/mode/{pid}?value=active").raise_for_status()

    def inject():
        now = int(time.time())
        main.app.state.values[did] = ({"Ping": telemetry.sample("error")}, now, None)
        with main.app.state.db:
            main.evaluate_alarms(main.app.state)

    c.portal.call(inject)
    event = db.execute(
        "SELECT id FROM incidents WHERE device=? AND end IS NULL", (did,)
    ).fetchone()
    assert event
    c.post(
        f"/api/devices?id={did}", json=dict(item, host="192.0.2.2")
    ).raise_for_status()
    with c.websocket_connect("/ws?v=3") as socket:
        current = next(d for d in socket.receive_json()["devices"] if d["id"] == did)
    assert (
        current["host"] == "192.0.2.2"
        and not current["results"]
        and not current["checked"]
    )
    assert db.execute("SELECT end FROM incidents WHERE id=?", tuple(event)).fetchone()[
        0
    ]
    c.portal.call(inject)
    c.post(f"/api/mode/{pid}?value=paused").raise_for_status()
    assert not db.execute(
        "SELECT id FROM incidents WHERE device=? AND end IS NULL", (did,)
    ).fetchone()
    assert did not in main.app.state.values


def device(name, check, measurement, **kwargs):
    d = dict(
        Device(
            name=name, trade="Test", checks=[check], production=1, **kwargs
        ).model_dump(),
        id=123,
    )
    d.update(results={check: measurement}, outage=False, blocked=[])
    d.update(telemetry.summarize(d, d["results"], int(time.time())))
    return d


def test_demand_stop_malformed_packets_jump_and_expiry():
    plan = phases.defaults(False)
    phase = plan["phases"][3]
    track = show.Track()

    def evaluate(now, demand=True):
        d = device(
            "MTC", show.MTC, track.snapshot(show.MTC, now), kind="Timecode-Signal"
        )
        return phases.evaluate(d, phase, plan, int(time.time()), demand=demand)["state"]

    for i in range(10):
        track.update((1, 0, 0, 0, 1, 2), 1 + i * 0.04)
    assert evaluate(1.37, False) == "Keine Anforderung"
    assert evaluate(1.37) == "Nicht erfüllt"
    track.update((10, 0, 0, 0, 1, 2), 1.4)
    assert track.data["jump"] == "Sprung"
    track.update((10, 0, 0, 2, 1, 2), 1.48)
    assert evaluate(1.49) == "Erfüllt"
    previous = track.last
    with pytest.raises(ValueError):
        track.update((1, 60, 0, 1, 1, 2), 1.5)
    assert track.last == previous
    assert evaluate(1.8) == "Nicht überprüfbar"
    assert evaluate(3) == "Nicht überprüfbar"
    assert track.snapshot(show.MTC, 3)["communication"] == "unknown"
    assert (
        show.compare(
            dict(track.data, running="true"),
            dict(track.data, received=4.0, running="true"),
        )
        is None
    )


def test_repeated_api_failure_concurrent_consumers_and_recovery():
    calls = []

    def route(request):
        assert request.method == "GET" and request.url.path == "/api/connections"
        calls.append(request)
        if len(calls) < 4:
            raise httpx.ConnectError("synthetic disconnect", request=request)
        if len(calls) == 4:
            return httpx.Response(200, content=b"not-json")
        return httpx.Response(
            200, json=[dict(label="Modul", enabled=True, status=dict(category="good"))]
        )

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(route)) as client:
            for index in range(5):
                batch = telemetry.Round(client)
                config = dict(companion="192.0.2.1", companion_port=8000)
                data = dict(instance="Modul", variables={})
                values = await asyncio.gather(
                    *(batch.run("Modul", data, config) for _ in range(16))
                )
                level = "ok" if index == 4 else "error"
                assert all(x["communication"] == level for x in values)
                assert len(calls) == index + 1

    asyncio.run(scenario())


def test_network_outage_localization_and_recovery():
    anchor = device("Referenz", "Ping", telemetry.sample("error"), segment="FOH")
    children = [
        device(str(i), "Ping", telemetry.sample("error"), segment="FOH")
        for i in range(12)
    ]
    other = device("Licht", "Ping", telemetry.sample("error"), segment="Licht")
    for i, d in enumerate([anchor, *children, other], 1):
        d["id"] = i
    config = {1: {"networks": [dict(name="FOH", anchor=1)]}}
    telemetry.causes([anchor, *children, other], config)
    assert all(x["outage"] and x["status"] == "unknown" for x in children)
    assert other["status"] == "error" and not other["outage"]
    anchor.update(network="ok", status="unknown")
    telemetry.causes([anchor, *children, other], config)
    assert not any(x["outage"] for x in children)


def test_camera_stop_and_battery_critical_then_optional_transmitter():
    plan = phases.defaults(False)
    phase = plan["phases"][3]

    def evaluate(d):
        return phases.evaluate(d, phase, plan, int(time.time()))

    for value, state in [
        ("true", "Erfüllt"),
        ("false", "Nicht erfüllt"),
        ("true", "Erfüllt"),
    ]:
        camera = device("Kamera", "Sony", telemetry.sample(comm="ok", recording=value))
        assert evaluate(camera)["state"] == state
    phase["rules"]["d:123"] = [
        dict(key="min", metric="battery_bars", value="2", severity="critical")
    ]

    def receiver(kind, bars=None):
        data = {"DEVICE_ID": "Test", "1 TX_TYPE": kind, "1 BATT_BARS": bars}
        return device("Funk", audio.SHURE, audio.radio_result(data))

    assert evaluate(receiver("QLXD2", 3))["state"] == "Erfüllt"
    critical = evaluate(receiver("QLXD2", 1))
    assert critical["state"] == "Nicht erfüllt" and critical["level"] == "critical"
    off = receiver("UNKN")
    assert (
        off["communication"] == "ok" and evaluate(off)["state"] == "Nicht überprüfbar"
    )
    phase["rules"]["d:123"] = [dict(key="optional")]
    assert evaluate(off)["state"] == "Keine Anforderung"


def test_source_disappears_while_sender_keeps_running():
    video.history.cache_clear()
    runtime = dict(frames=1, running=True, sources=["A"])
    source = dict(protocolVersion=1, instanceID="synthetic", runtime=runtime)

    def observe(now):
        return video.multiview(source, dict(production=10, id=1), now)

    assert observe(0)["metrics"]["visible"] == ["A"]
    runtime.update(frames=125, sources=[])
    current = observe(5)
    assert current["signal"] == "ok" and current["metrics"]["visible"] == []
    decoder = video.assess(dict(name="Test", connected=False), {}, "ok")
    assert decoder["network"] == decoder["communication"] == "ok"
    assert decoder["signal"] == "error"
    video.history.cache_clear()


def test_cpu_and_ssd_critical_incidents_recover_without_duplicates():
    with closing(sqlite3.connect(":memory:")) as db:
        main.initialize(db)
        settings = system_metrics.Settings()
        triggers = {}

        def sample(t, cpu, ssd):
            s = dict.fromkeys(system_metrics.SIGNALS)
            s.update(stamp=t, cpu=cpu, ssd=ssd)
            return system_metrics.alerts(db, 1, s, settings, triggers)

        assert not sample(1, 15, 200)
        assert not sample(2, 100, 0)
        assert sample(35, 100, 0) == {"cpu": "error", "ssd": "error"}
        assert sample(40, 100, 0) == {"cpu": "error", "ssd": "error"}
        assert (
            db.execute("SELECT count(*) FROM incidents WHERE end IS NULL").fetchone()[0]
            == 2
        )
        sample(42, 10, 200)
        assert not sample(80, 10, 200)
        assert (
            db.execute("SELECT count(*) FROM incidents WHERE end=80").fetchone()[0] == 2
        )


def test_repeated_adapter_exception_isolated_until_recovery(monkeypatch):
    from types import SimpleNamespace

    calls = []

    async def simulate(name, d, c):
        if name == "Ping":
            calls.append(d["id"])
            if len(calls) <= 3:
                raise RuntimeError("synthetic adapter failure")
        return telemetry.sample("ok", "ok", "ok")

    monkeypatch.setattr(telemetry.Round, "run", staticmethod(simulate))

    async def exercise(db):
        state = SimpleNamespace(db=db, revision=0, round_id=0, values={}, pending={})
        for i in range(4):
            await main.poll(state, None)
            failed = state.values[key][0]["Ping"]
            if i < 3:
                assert "Hinweis" in failed["metrics"] and failed["network"] != "ok"
                assert state.values[key][2] is None
            else:
                assert failed["network"] == "ok" and state.values[key][2]
            assert state.values[1][0]["Demo"]["network"] == "ok"
            assert not state.inflight

    with closing(sqlite3.connect(":memory:")) as db:
        main.initialize(db)
        with db:
            pid = db.execute(
                "INSERT INTO productions(name,mode) VALUES('Synthetic','active')"
            ).lastrowid
            phases.ensure(db, pid)
            d = Device(
                name="Fake",
                production=pid,
                trade="Test",
                host="192.0.2.1",
                checks=["Ping"],
            )
            key = db.execute(
                "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
            ).lastrowid
        asyncio.run(exercise(db))
    assert calls == [key] * 4
