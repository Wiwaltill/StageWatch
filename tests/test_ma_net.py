import asyncio
import socket
from types import SimpleNamespace
from backend import ma_net as ma, light_agent as agent

HOST = "192.168.10.2"
LOCAL = "192.168.10.1"


def packet(show=b"Show A"):
    b = bytearray(268)
    b[:12] = bytes.fromhex("4253088101001c00") + socket.inet_aton(HOST)
    for start, text in [(56, b"Mac"), (88, b"Local"), (120, show), (184, b"FOH")]:
        b[start:start+len(text)] = text
    return bytes(b)


def test_station_change_and_independent_expiry(monkeypatch):
    clock = SimpleNamespace(monotonic=lambda: 0)
    monkeypatch.setattr(ma, "time", clock)
    r = ma.Reader.__new__(ma.Reader)
    r.hosts, r.last = {HOST: socket.inet_aton(HOST)}, {}
    for bad in (packet()[:-1], packet(b"\xff"), packet(b"\n"), bytes(268)):
        r.accept(HOST, ma.ADMIN, bad)
    r.accept(LOCAL, ma.ADMIN, packet())
    assert not r.last
    r.accept(HOST, ma.ADMIN, packet())
    assert r.status(HOST)["show"] == "Show A" and r.status(HOST)["traffic"] == "unknown"
    r.accept(HOST, ma.ADMIN, packet(b"Show B"))
    r.accept(HOST, ma.SESSION, bytes.fromhex("42535480") + packet()[4:28])
    assert r.status(HOST)["show"] == "Show B" and r.status(HOST)["traffic"] == "ok"
    clock.monotonic = lambda: 4
    assert r.status(HOST)["traffic"] == "warning"
    monkeypatch.setattr(ma, "readers", {LOCAL: r})
    import time
    rx = SimpleNamespace(latest={HOST: (time.monotonic(), ["1", "1", "2"], {"monitor": "off"})})
    monkeypatch.setattr(agent, "listeners", {LOCAL: rx})
    d = dict(id=1, production=1, host=HOST, options=dict(listen_ip=LOCAL, maNet="1"))
    result = asyncio.run(agent.probe(agent.CHECKS[0], d, {}, None))
    assert result["signal"] == "warning" and result["operation"] == "ok"
    clock.monotonic = lambda: 6
    assert r.status(HOST) == {"admin": "warning", "traffic": "warning"}


def test_socket_sharing_cleanup(monkeypatch):
    calls = []
    class Fake:
        def __init__(self, local):
            calls.append(local)
            self.hosts, self.last = {}, {}
        def close(self):
            calls.append("closed")
    monkeypatch.setattr(ma, "Reader", Fake)
    monkeypatch.setattr(ma, "readers", {})
    ma.reconcile({LOCAL: {HOST}})
    ma.reconcile({LOCAL: {HOST}})
    ma.reconcile({})
    assert calls == [LOCAL, "closed"]
