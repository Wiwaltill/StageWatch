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
