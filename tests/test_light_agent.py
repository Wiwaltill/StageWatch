import asyncio
import time

from backend import light_agent as agent, phases, telemetry

LOCAL = "192.168.10.1"
HOST = "192.168.10.2"


def device(index):
    return dict(id=index + 1, production=1, name="Licht", trade="Licht", kind="USB-Gerät", maintenance=False,
                host=HOST, options={"listen_ip": LOCAL}, checks=[agent.CHECKS[index]])


def test_separate_states_and_expiry(monkeypatch):
    receiver = agent.Listener.__new__(agent.Listener)
    receiver.allowed = {HOST}
    receiver.latest = {}
    monkeypatch.setattr(agent, "listeners", {LOCAL: receiver})

    def read(index):
        d = device(index)
        name = d["checks"][0]
        r = asyncio.run(agent.probe(name, d, {}, None))
        return telemetry.summarize(d, {name: r}, int(time.time()))["status"]

    receiver.accept(HOST, b"SWA1:1:1")
    receiver.accept(HOST, b"SWA1:1:1:30")
    receiver.accept(HOST, b"SWA1:1:1\n")
    assert read(0) == "unknown"
    receiver.accept(HOST, b'SWA2:1:0:2:{"monitor":"off"}')
    assert read(0) == "ok" and read(1) == "error"
    receiver.accept(HOST, b'SWA2:0:1:2:{"monitor":"off"}')
    assert read(0) == "error" and read(1) == "ok"
    receiver.accept(HOST, b'SWA2:1:?:2:{"monitor":"off"}')
    assert read(1) == "unknown"
    receiver.latest[HOST] = (time.monotonic() - 10, ["1", "1", "2"])
    assert read(0) == read(1) == "unknown"


def test_shared_listener_lifecycle(monkeypatch):
    class Stub:
        def __init__(self, local):
            self.latest = {}
            self.closed = False

        def close(self):
            self.closed = True

    monkeypatch.setattr(agent, "Listener", Stub)
    monkeypatch.setattr(agent, "listeners", {})
    d = device(0)
    agent.reconcile([d, device(1)])
    receiver = agent.listeners[LOCAL]
    assert receiver.allowed == {HOST}
    agent.reconcile([dict(d, maintenance=True), dict(d, checks=["Demo"]),
                     dict(d, options={"listen_ip": "0.0.0.0"})])
    assert not agent.listeners and receiver.closed
    assert not telemetry.enabled(agent.CHECKS[0], dict(d, options={}), {})


def test_agent_phase_defaults():
    plan = phases.defaults(False)
    for i in range(2):
        rules, _ = phases.resolve(device(i), plan["phases"][3], plan, False)
        assert {"key": "ready"} in rules


def test_heartbeat_timeout_and_invalid_interval(monkeypatch):
    receiver = agent.Listener.__new__(agent.Listener)
    receiver.allowed = {HOST}
    receiver.latest = {}
    monkeypatch.setattr(agent, "listeners", {LOCAL: receiver})
    for suffix, ttl in [(b":2", 9), (b":30", 37), (b":60", 67)]:
        receiver.accept(HOST, b"SWA2:1:0" + suffix + b':{"monitor":"off"}')
        receiver.accept(HOST, b"SWA1:0:1:999")
        _, fields, event = receiver.latest[HOST]
        for age, expected in [(ttl - 1, "ok"), (ttl + 1, "unknown")]:
            receiver.latest[HOST] = time.monotonic() - age, fields, event
            result = asyncio.run(agent.probe(agent.CHECKS[0], device(0), {}, None))
            assert result["operation"] == expected


def test_one_light_mac_creates_or_reuses_children(tmp_path, monkeypatch):
    from backend.main import app, devices
    from tests.client import TestClient

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    with TestClient(app) as c:
        for template in ("", "?template=karneval"):
            pid = c.post("/api/productions" + template, json={"name": "Test" + template}).json()
            def items():
                return [d for d in c.portal.call(devices, app.state.db) if d["production"] == pid]

            existing = next((d for d in items() if d["name"] == "MacBook Licht"), None)
            path = "/api/devices" + (f"?id={existing['id']}" if existing else "")
            body = dict(production=pid, name="MacBook Licht", kind="Rechner", trade="Licht",
                        host=HOST, checks=["Ping"], options={"lightAgent": "1", "listen_ip": LOCAL})
            response = c.post(path, json=body)
            response.raise_for_status()
            parent = response.json()
            children = [d for d in items() if d["dependencies"] == [parent]]
            assert [d["checks"] for d in children] == [[k] for k in agent.CHECKS]
            assert all(d["host"] == HOST and d["options"]["listen_ip"] == LOCAL for d in children)
            path = f"/api/devices?id={parent}"
            c.post(path, json=dict(body, host="192.168.10.3")).raise_for_status()
            after = [d for d in items() if d["dependencies"] == [parent]]
            assert [d["id"] for d in after] == [d["id"] for d in children]
            assert all(d["host"] == "192.168.10.3" for d in after)
            assert c.post(path, json=dict(body, host=LOCAL)).status_code == 400
            assert next(d for d in items() if d["id"] == parent)["host"] == "192.168.10.3"


def test_sysmon_whitelist_and_history_does_not_override_usb(monkeypatch):

    r = agent.Listener.__new__(agent.Listener)
    r.allowed = {HOST}
    r.latest = {}
    monkeypatch.setattr(agent, "listeners", {LOCAL: r})
    payload = b'SWA2:1:0:30:{"monitor":"received","parameters":"12:30:00 1024","key":"12:29:00 starter"}'
    for invalid in [payload.replace(b"30:", b"99:", 1), payload.replace(b"key", b"log"),
                    payload.replace(b"starter", b"private"), payload + b"x",
                    payload.replace(b"received", b"off")]:
        r.accept(HOST, invalid)
    r.accept(LOCAL, payload)
    assert not r.latest
    r.accept(HOST, payload)
    for i, check in enumerate(agent.CHECKS):
        d = dict(device(i), production=1)
        result = asyncio.run(agent.probe(check, d, {}, None))
        if i:
            assert result["operation"] == "error" and "sysmon" not in result["metrics"]
        else:
            assert result["metrics"]["sysmon"]["parameters"].endswith("1024")
            assert result["metrics"]["sysmonVia"] == "Agent"
    r.accept(HOST, b'SWA2:0:1:2:{"monitor":"received","login":"12:31:00 in"}')
    assert "sysmon" not in asyncio.run(agent.probe(
        agent.CHECKS[0], dict(device(0), production=1), {}, None))["metrics"]


def test_mac_metrics_scope_expiry_and_compatibility(monkeypatch):
    receiver = agent.Listener.__new__(agent.Listener)
    receiver.allowed = {HOST}
    receiver.latest = {}
    monkeypatch.setattr(agent, "listeners", {LOCAL: receiver})
    devices = [device(0), device(1), device(0)]
    prefix = b'SWA3:1:0:30:{"monitor":"off"}\n'
    values = b'{"total":1024,"available":256,"count":8,"model":"Apple M1 Pro","appCpu":132}'
    for bad in [b'{}', values[:-1] + b',"cpu":NaN}', values[:-1] + b',"extra":"raw"}',
                values.replace(b'256', b'2000'), values.replace(b'132', b'true')]:
        receiver.accept(HOST, prefix + bad)
    receiver.accept(LOCAL, prefix + values)
    assert not receiver.latest
    receiver.accept(HOST, prefix + values)
    row, = agent.performance(devices)
    assert row["sample"]["ram"] == 75 and row["sample"]["appCpu"] == 132
    assert "cpu" not in row["sample"] and row["interval"] == 30
    assert not agent.performance([dict(device(0), maintenance=True), device(1)])
    assert receiver.latest[HOST][2] == {"monitor": "off"}
    receiver.latest[HOST] = (time.monotonic() - 38, *receiver.latest[HOST][1:])
    assert agent.performance(devices) == [dict(name="Licht", status="missing")]
    receiver.accept(HOST, b'SWA2:1:1:60:{"monitor":"off"}')
    assert agent.performance(devices) == [dict(name="Licht", status="legacy")]


def test_system_comparison_only_for_selected_active_production(monkeypatch):
    import json
    import sqlite3
    from fastapi import FastAPI
    from backend import system_metrics

    app = FastAPI()
    system_metrics.install(app)
    db = app.state.db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE productions(id INTEGER, demo INTEGER, mode TEXT);
        INSERT INTO productions VALUES (1,0,'active'),(2,0,'active');
        CREATE TABLE devices(config TEXT);
    """)
    system_metrics.configure(db)
    db.execute("INSERT INTO devices VALUES (?)", (json.dumps(device(0)),))
    app.state.host_latest = dict(stamp=1)
    app.state.host_history = {}
    app.state.host_alarms = {}
    receiver = agent.Listener.__new__(agent.Listener)
    receiver.allowed = {HOST}
    receiver.latest = {}
    monkeypatch.setattr(agent, "listeners", {LOCAL: receiver})
    receiver.accept(HOST, b'SWA3:1:0:60:{"monitor":"off"}\n{"total":1024,"count":8,"cpu":24}')
    read = next(r.endpoint for r in app.routes if r.path == "/api/system/{pid}" and "GET" in r.methods)
    assert asyncio.run(read(1))["lights"][0]["sample"]["cpu"] == 24
    assert not asyncio.run(read(2))["lights"]
    for mode, demo in [("draft", 0), ("active", 1)]:
        db.execute("UPDATE productions SET mode=?, demo=?", (mode, demo))
        assert not asyncio.run(read(1))["lights"]
    db.close()


def test_wake_routing_and_phase_change(monkeypatch):
    from unittest.mock import Mock
    r = agent.Listener.__new__(agent.Listener)
    r.allowed = {HOST}
    r.latest, r.wanted, r.channels = {}, {}, {}
    r.sock = Mock()
    monkeypatch.setattr(agent, "listeners", {LOCAL: r})
    d = device(0)
    assert not agent.wake_targets([d], {})
    assert not agent.wake_targets([dict(d, maintenance=True)], {1: True})
    targets = agent.wake_targets([d, dict(d, production=2)], {1: False, 2: True})
    assert targets == {LOCAL: {HOST: True}}
    agent.publish_wake(targets)
    packet = b'SWA3:1:0:30:{"monitor":"off"}\n{"total":1024,"count":8}'
    tag = b'A' * 32
    query = b'SWQ:' + tag + b':off:' + packet
    r.receive_packet(HOST, 55000, packet)
    r.receive_packet(LOCAL, 55000, query)
    r.receive_packet(HOST, 55000, query + b'!')
    r.sock.sendto.assert_not_called()
    r.receive_packet(HOST, 55000, query)
    r.sock.sendto.assert_called_once_with(b'SWR:' + tag + b':1:1', (HOST, 55000))
    assert agent.performance([d])[0]["sample"]["wake"] == "off"
    agent.publish_wake({LOCAL: {HOST: False}})
    r.sock.sendto.assert_called_with(b'SWR:' + tag + b':2:0', (HOST, 55000))
    r.latest[HOST] = (time.monotonic() - 40, *r.latest[HOST][1:])
    agent.publish_wake(targets)
    assert r.sock.sendto.call_count == 2


def test_auto_receiver_on_save_and_offline_edit(tmp_path, monkeypatch):
    from backend import main
    from tests.client import TestClient

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    with TestClient(main.app) as client:
        pid = client.post("/api/productions", json={"name": "Lichtnetz"}).json()
        body = dict(production=pid, name="Licht-Mac", kind="Rechner", trade="Licht",
                    host=HOST, checks=["Ping"], options={"lightAgent": "1"})
        monkeypatch.setattr(main, "receiver_ip", lambda peer, previous: None)
        assert client.post("/api/devices", json=body).status_code == 400
        monkeypatch.setattr(main, "receiver_ip", lambda peer, previous: LOCAL)
        parent = client.post("/api/devices", json=body).json()
        path = f"/api/devices?id={parent}"
        def group():
            return [d for d in client.portal.call(main.devices, main.app.state.db)
                    if d["production"] == pid]
        assert [d["options"]["listen_ip"] for d in group()] == [LOCAL] * 3
        monkeypatch.setattr(main, "receiver_ip", lambda peer, previous: None)
        assert client.post(path, json=dict(body, name="Licht")).is_success
        assert [d["options"]["listen_ip"] for d in group()] == [LOCAL] * 3
        assert client.post(path, json=dict(body, host="10.0.0.4")).status_code == 400
        body["options"]["listen_ip"] = "10.0.0.5"
        assert client.post(path, json=dict(body, host="10.0.0.4")).is_success
        assert [d["options"]["listen_ip"] for d in group()] == ["10.0.0.5"] * 3
