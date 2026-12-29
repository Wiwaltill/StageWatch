import asyncio
import time

from backend import light_agent as agent, phases, telemetry

LOCAL = "192.168.10.1"
HOST = "192.168.10.2"


def device(index):
    return dict(id=index + 1, name="Licht", trade="Licht", kind="USB-Gerät", maintenance=False,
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

    receiver.accept(LOCAL, b"SWA1:1:1")
    receiver.accept(HOST, b"SWA1:1:1\n")
    assert read(0) == "unknown"
    receiver.accept(HOST, b"SWA1:1:0")
    assert read(0) == "ok" and read(1) == "error"
    receiver.accept(HOST, b"SWA1:0:1")
    assert read(0) == "error" and read(1) == "ok"
    receiver.accept(HOST, b"SWA1:1:?")
    assert read(1) == "unknown"
    receiver.latest[HOST] = (time.monotonic() - 8, ["1", "1"])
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
    for suffix, ttl in [(b"", 7), (b":30", 37), (b":60", 67)]:
        receiver.accept(HOST, b"SWA1:1:0" + suffix)
        receiver.accept(HOST, b"SWA1:0:1:999")
        _, fields = receiver.latest[HOST]
        for age, expected in [(ttl - 1, "ok"), (ttl + 1, "unknown")]:
            receiver.latest[HOST] = time.monotonic() - age, fields
            result = asyncio.run(agent.probe(agent.CHECKS[0], device(0), {}, None))
            assert result["operation"] == expected
