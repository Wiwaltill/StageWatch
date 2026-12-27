import asyncio
from types import SimpleNamespace
import pytest
from backend import switches as sw


def test_net_snmp_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(sw.Path, "home", lambda: tmp_path)
    root = tmp_path / ".stagewatch" / "snmp" / "127.0.0.1"
    for path in (root.parent.parent, root.parent, root):
        path.mkdir(mode=0o700)
    file = root / "snmp.conf"
    file.write_text("test-only")
    file.chmod(0o644)
    with pytest.raises(PermissionError):
        sw.profile(root.name)
    file.chmod(0o600)
    assert sw.profile(root.name) == root

    async def command(*args, **kwargs):
        assert args[0] == "/usr/bin/snmpget" and "authPriv" in args
        assert "test-only" not in repr((args, kwargs))

        async def communicate():
            return (
                b'.1.3.6.1.2.1.1.5.0 = "FOH"\n.1.3.6.1.2.1.1.1.0 = No Such Object\n',
                None,
            )

        return SimpleNamespace(communicate=communicate, returncode=0)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", command)
    assert asyncio.run(sw.get(root.name, "3", ["1.5.0", "1.1.0"])) == {"1.5.0": "FOH"}


def test_m4250_reads(monkeypatch):
    calls = []

    async def read(host, version, oids):
        calls.append(oids)
        values = {
            "1.3.0": "1000",
            sw.POE["poeBudget"]: "125",
            sw.POE["poeUse"]: "60",
            sw.IF["link"] + ".18": "2",
        }
        return {oid: values[oid] for oid in oids if oid in values}

    monkeypatch.setattr(sw, "get", read)
    d = dict(
        production=8,
        id=3,
        host="127.0.0.1",
        options=dict(
            snmpPoe="1", linkRequired="8", ifIndices=",".join(map(str, range(11, 23)))
        ),
    )

    async def scenario():
        batch = SimpleNamespace(limit=asyncio.Semaphore(1))
        sw.state.cache_clear()
        result = await sw.probe("M4250", d, {}, batch)
        assert result["metrics"]["poeFree"] == 65
        assert result["metrics"]["linkLoss"] == [8]
        assert result["operation"] == "error"
        size = len(calls)
        assert result == await sw.probe("M4250", d, {}, batch)
        assert len(calls) == size
        d["options"]["ifIndices"] = ""
        assert (await sw.probe("M4250", d, {}, batch))["communication"] == "unknown"

    asyncio.run(scenario())


def test_independent_rates():
    before = dict(rxBytes=0, txBytes=100, link=1, speed=1000, reset=0)
    after = dict(before, rxBytes=125000000, txBytes=250000100)
    sw.utilization(after, before, 2)
    assert after["rxPct"] == 50 and after["txPct"] == 100
    for new in [
        dict(before, reset=1),
        dict(before, link=2),
        dict(before, speed=0),
        dict(before),
    ]:
        sw.utilization(new, after, 1)
        assert "tx" not in new and "rx" not in new
