from types import SimpleNamespace
import sqlite3

import pytest
from pydantic import ValidationError

from backend import system_metrics as host


def test_rates_and_unknown_link():
    assert host.delta(10, 11, 1) is None
    assert host.delta(100, 50, 45) is None
    old = {"en0": SimpleNamespace(bytes_recv=0, bytes_sent=100)}
    new = {"en0": SimpleNamespace(bytes_recv=10_000_000, bytes_sent=5_000_100)}

    def result(speed):
        return host.links(
            old, new, {"en0": SimpleNamespace(speed=speed, isup=True)}, {}, 1
        )[0]

    assert result(0)["rxPct"] is None
    assert result(100)["rxPct"] == 80
    assert result(100)["txPct"] == 40
    active = result(100)
    assert host.throughput([active, dict(active, name="lo0")], "rx") == 80
    assert host.throughput([active, dict(active, name="en1")], "tx") == 80
    assert host.throughput([dict(active, up=False)], "tx") is None
    assert host.throughput([dict(active, rx=None)], "rx") is None


def test_threshold_hysteresis():
    t = host.Trigger()
    limit = host.Settings().limits["cpu"]
    assert t.evaluate("cpu", 90, limit, 10) is None
    assert t.evaluate("cpu", 90, limit, 39) is None
    assert t.evaluate("cpu", 90, limit, 40) == "warning"
    assert t.evaluate("cpu", 78, limit, 50) == "warning"
    assert t.evaluate("cpu", 60, limit, 60) == "warning"
    assert t.evaluate("cpu", 60, limit, 90) is None
    assert t.evaluate("ssd", 20, host.Limit(error=30, delay=0), 100) == "error"
    with pytest.raises(ValidationError):
        host.Settings(apps=["", "StageWatch"])


def test_rollup():
    points = host.History()
    for i in range(1500):
        points.append(
            dict(stamp=i * 5, cpu=100 if i == 1 else 1, gpu=None, ram=20, net=0)
        )
    assert len(points.raw) == 720
    assert len(points.series(0)) <= 360
    assert points.series(0)[0]["cpu"] == 100
    assert all("gpu" not in p for p in points.series(1))


def test_host_incidents():
    db = sqlite3.connect(":memory:")
    db.executescript(
        """
    CREATE TABLE productions(id INTEGER PRIMARY KEY,demo INTEGER,mode TEXT);
    INSERT INTO productions VALUES (1,1,'active'),(2,0,'active'),(3,0,'paused');
    CREATE TABLE incidents(id INTEGER PRIMARY KEY,device INTEGER,production INTEGER,
        name TEXT,level TEXT,reason TEXT,start INTEGER,end INTEGER,closure TEXT,phase TEXT);
    """
    )
    host.configure(db)
    assert host.active_ids(db) == {2}
    settings = host.config(db, 2)
    s = dict.fromkeys(host.SIGNALS)
    s.update(stamp=1, thermal=3)
    triggers = {}
    for _ in range(3):
        assert host.alerts(db, 2, s, settings, triggers) == {"thermal": "critical"}
    assert db.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 1
    s.update(stamp=6, thermal=0)
    assert host.alerts(db, 2, s, settings, triggers) == {}
    assert db.execute("SELECT end FROM incidents").fetchone()[0] == 6
    db.close()


def test_gpu_requires_unique_valid_sensor(monkeypatch):
    monkeypatch.setattr(host, "MAC", True)
    monkeypatch.setattr(host.os, "uname", lambda: SimpleNamespace(machine="arm64"))
    for data, expected in [
        (b"", None),
        (b'"Device Utilization %"=101', None),
        (b'"Device Utilization %"=19', 19),
        (b'"Device Utilization %"=37 ' * 2, None),
    ]:
        monkeypatch.setattr(host.subprocess, "check_output", lambda *a, **kw: data)
        assert host.gpu() == expected


def test_mac_link_bytes_crosses_32_bit_boundary(monkeypatch):
    def read(command, **kwargs):
        assert command == ["/usr/sbin/netstat", "-ibn"]
        return b"""Name Mtu Network Address Ipkts Ierrs Ibytes Opkts Oerrs Obytes Coll
en23 1500 <Link#29> 00:11:22:33:44:55 10 0 101000000 20 0 4344967296 0
en23 1500 192.168.1 192.168.1.1 10 - 1 20 - 2 -
en0 1500 <Link#14> 1 0 1000 2 0 9000000000 0
"""

    monkeypatch.setattr(host.subprocess, "check_output", read)
    totals = host.mac_link_bytes()
    assert totals["en0"] == (1000, 9000000000)
    rx, tx = totals["en23"]
    old = {"en23": SimpleNamespace(bytes_recv=1000000, bytes_sent=2**32-50000000)}
    new = {"en23": SimpleNamespace(bytes_recv=rx, bytes_sent=tx)}
    stats = {"en23": SimpleNamespace(speed=1000, isup=True)}
    rates = host.links(old, new, stats, {}, 5)
    assert host.throughput(rates, "tx") == 160
    assert host.throughput(rates, "rx") == 160
