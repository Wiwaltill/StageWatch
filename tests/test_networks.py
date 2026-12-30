import asyncio
import socket
from types import SimpleNamespace

from backend import adapters, networks


def link(ip, mask="255.255.255.0"):
    return SimpleNamespace(family=socket.AF_INET, address=ip, netmask=mask)


def test_two_adapters_and_change():
    stats = {k: SimpleNamespace(isup=True) for k in ("en0", "en7", "lo0")}
    addresses = {
        "en0": [link("192.168.2.34"), link("10.0.0.2", "255.0.0.0")],
        "en7": [link("192.168.1.31"), link("10.2.3.4")],
        "lo0": [link("127.0.0.1")],
    }
    nets = networks.active_subnets(stats, addresses)
    assert len(nets) == 4
    assert networks.group_for("192.168.1.1", nets) == "192.168.1.0/24 · en7"
    assert networks.group_for("192.168.2.90", nets) == "192.168.2.0/24 · en0"
    assert networks.group_for("10.2.3.1", nets) == "10.2.3.0/24 · en7"
    stats["en7"].isup = False
    nets = networks.active_subnets(stats, addresses)
    assert networks.group_for("10.2.3.1", nets) == "10.0.0.0/8 · en0"
    assert networks.group_for("192.168.1.1", nets) == "Automatische Route"


def test_duplicate_network_and_invalid_mask():
    stats = {k: SimpleNamespace(isup=True) for k in ("en0", "en1")}
    nets = networks.active_subnets(
        stats,
        {
            "en0": [link("10.1.2.3", "invalid"), link("192.168.1.3")],
            "en1": [link("192.168.1.4")],
        },
    )
    assert networks.group_for("192.168.1.7", nets) == "192.168.1.0/24"
    assert networks.group_for(None, nets) == ""
    assert networks.group_for("127.0.0.1", nets) == "Lokal"


def test_ping_uses_os_route(monkeypatch):
    async def launch(*args, **kwargs):
        assert args[1:] == ("-n", "-c", "1", "192.0.2.1")
        return SimpleNamespace(wait=lambda: asyncio.sleep(0, result=0), returncode=0)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)
    result = asyncio.run(adapters.ping(dict(host="192.0.2.1", local_ip="192.0.2.33")))
    assert result.network == "ok" and result.operation == "unknown"


def test_receiver_ip_only_on_unambiguous_active_network(monkeypatch):
    up = SimpleNamespace(isup=True)
    stats = {"vlan3": up, "en0": up, "vlan2": SimpleNamespace(isup=False)}
    addresses = {"vlan3": [link("10.0.0.5", "255.0.0.0")],
                 "en0": [link("192.168.1.12")], "vlan2": [link("10.0.0.9")]}
    monkeypatch.setattr(networks.psutil, "net_if_stats", lambda: stats)
    monkeypatch.setattr(networks.psutil, "net_if_addrs", lambda: addresses)
    assert networks.receiver_ip("10.0.0.4") == "10.0.0.5"
    assert networks.receiver_ip("10.0.0.5") is None
    assert networks.receiver_ip("10.255.255.255") is None
    assert networks.receiver_ip("172.16.0.4") is None
    stats["vlan2"] = up
    assert networks.receiver_ip("10.0.0.4") is None
    assert networks.receiver_ip("10.0.0.4", "10.0.0.5") == "10.0.0.5"
    addresses["vlan2"] = [link("10.0.0.5")]
    assert networks.receiver_ip("10.0.0.4") is None
