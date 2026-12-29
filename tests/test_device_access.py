import asyncio
from ipaddress import IPv4Network
from types import SimpleNamespace

import pytest

from backend import device_access, discovery, magewell, snmp_access, surfaces, switches


@pytest.mark.parametrize("key", [snmp_access.key, magewell.origin])
def test_private_scope(key):
    d = dict(id=1, production=2, host="10.0.0.1", options={"discoveryMac": "00:01:02:03:04:05"})
    assert key(d) == key(dict(d, host="10.0.0.2"))
    assert key(d) != key(dict(d, production=3))
    assert key(d) != key(dict(d, id=2))
    assert key(d) != key(dict(d, options={"discoveryMac": "00:01:02:03:04:06"}))
    assert not key(dict(d, options={"discoveryMac": "bad"}))
    assert key(dict(d, options={})) != key(dict(d, options={}, host="10.0.0.2"))


def test_passive_guard(monkeypatch):
    d = dict(id=1, production=2, host="10.0.0.1", options={"discoveryMac": "00:01:02:03:04:05"})
    monkeypatch.setattr(discovery, "interfaces", lambda: ({IPv4Network("10.0.0.0/24"): ["en0"]}, set()))
    line = "? (10.0.0.1) at 0:1:2:3:4:5 on en0"
    arp = line

    async def output(*args, **kwargs):
        return arp

    monkeypatch.setattr(discovery, "output", output)
    assert asyncio.run(device_access.verified(d))
    for arp in [None, line.replace(":5 ", ":6 "), line + "\n" + line.replace(".1)", ".2)")]:
        assert not asyncio.run(device_access.verified(d))

    monkeypatch.setattr(surfaces, "credential", lambda k: "test")
    batch = SimpleNamespace(limit=asyncio.Semaphore(1))
    with pytest.raises(magewell.httpx.RequestError, match="Ziel"):
        asyncio.run(magewell.summary(d, batch))
    result = asyncio.run(switches.probe("M4250", d, {}, batch))
    assert "MAC" in result["metrics"]["Hinweis"]


def test_switch_vlan_alias(monkeypatch):
    d = dict(host="10.0.0.1", options={"discoveryMac": "00:01:02:03:04:05"})
    nets = {IPv4Network("10.0.0.0/24"): ["en0"], IPv4Network("10.0.30.0/24"): ["vlan2"]}
    monkeypatch.setattr(discovery, "interfaces", lambda: (nets, set()))
    line = "? (10.0.0.1) at 0:1:2:3:4:5 on en0"
    alias = "? (10.0.30.1) at 0:1:2:3:4:5 on vlan2"
    arp = line + "\n" + alias

    async def output(*args, **kwargs):
        return arp

    monkeypatch.setattr(discovery, "output", output)
    assert asyncio.run(device_access.verified(d, switch=True))
    assert not asyncio.run(device_access.verified(d))
    wrong = line.replace(":5 ", ":6 ")
    for arp in [alias, wrong, line + "\n" + wrong, line + "\n" + line.replace(".1)", ".2)")]:
        assert not asyncio.run(device_access.verified(d, switch=True))


def test_large_arp_complete_snapshot(monkeypatch):
    net = IPv4Network("10.0.0.0/16")
    monkeypatch.setattr(discovery, "interfaces", lambda: ({net: ["en0"]}, set()))
    d = dict(host="10.0.0.1", options={"discoveryMac": "00:01:02:03:04:05"})
    first = b"? (10.0.0.1) at 0:1:2:3:4:5 on en0\n"
    blob = b"? (10.0.0.2) at (incomplete) on en0 ifscope [ethernet]\n" * 13000
    assert len(blob) > 512 * 1024

    class Process:
        returncode = None

        async def wait(self):
            self.returncode = code
            return code

    async def create(*args, **kwargs):
        proc = Process()
        proc.stdout = asyncio.StreamReader()
        proc.stdout.feed_data(data)
        proc.stdout.feed_eof()
        return proc

    monkeypatch.setattr(asyncio, "create_subprocess_exec", create)
    code = 0
    data = blob + first
    assert asyncio.run(device_access.verified(d))
    assert asyncio.run(discovery.output("/usr/sbin/arp", "-an")) == first.decode()
    data = first + b"".join(
        f"? (10.0.{i // 256}.{i % 256}) at 0:1:2:3:4:8 on en0\n".encode()
        for i in range(256, 15000)
    )
    assert asyncio.run(device_access.verified(d))
    for conflict in [first.replace(b":5 ", b":6 "), first.replace(b".1)", b".3)")]:
        data = first + blob + conflict
        assert not asyncio.run(device_access.verified(d))
    code = 1
    data = first
    assert not asyncio.run(device_access.verified(d))
