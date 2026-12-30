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


def test_snmp_access(tmp_path, monkeypatch):
    from backend import access, surfaces, snmp_access, telemetry
    from backend.main import app
    from tests.client import TestClient

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "db"))
    monkeypatch.setattr(surfaces, "private_folder", lambda: tmp_path / "credentials")
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name": "Test"}).json()
        host = "192.168.10.101"
        data = dict(
            production=pid,
            name="Test",
            trade="Netzwerk",
            host=host,
            checks=["M4250", "Ping"],
        )
        device = c.post("/api/devices", json=data).json()
        url = f"/api/snmp/{pid}/{device}"
        d = dict(data, id=device)
        body = dict(
            action="save",
            user="monitor",
            password="test-pass!",
            host=host,
            level="authNoPriv",
        )
        assert not telemetry.enabled("M4250", d, {})
        assert c.post(url, json=dict(body, host="192.168.10.102")).status_code == 409
        assert (
            c.post(url, json=dict(body, password="testpass\nincludeFile x")).status_code
            == 400
        )
        assert c.post(url, json=dict(body, level="noAuthNoPriv")).status_code == 409
        assert c.post(url, json=body).json() == {
            "saved": True,
            "persistent": True,
            "protocol": "SHA",
        }
        assert (
            c.post(url, json=dict(body, protocol="SHA512")).json()["protocol"]
            == "SHA512"
        )
        assert (
            c.post(url, json=dict(host=host, action="status")).json()["protocol"]
            == "SHA512"
        )
        assert snmp_access.credentials(d).startswith("SHA512:")
        assert telemetry.enabled("M4250", d, {})
        assert not snmp_access.credentials(dict(d, id=device + 1))
        assert not snmp_access.credentials(dict(d, options={"snmpVersion": "2c"}))
        assert (
            next((tmp_path / "credentials").iterdir()).stat().st_mode & 0o777 == 0o600
        )
        with monkeypatch.context() as local:
            local.setattr(access, "loopback", lambda request: False)
            assert c.post(url, json=body).status_code == 403
        assert not c.post(url, json=dict(host=host, action="forget")).json()["saved"]
        assert not telemetry.enabled("M4250", d, {})


def test_managed_snmp_get(monkeypatch):
    from backend import snmp_access
    import base64

    async def command(*args, **kwargs):
        assert args[0] == "/usr/bin/snmpget" and "authNoPriv" in args
        assert "test-pass!" not in repr((args, kwargs))
        conf = sw.Path(kwargs["env"]["SNMPCONFPATH"]) / "snmp.conf"
        assert conf.stat().st_mode & 0o777 == 0o600
        assert conf.read_text().splitlines() == [
            "defSecurityName monitor",
            "defAuthType SHA",
            "defAuthPassphrase test-pass!",
        ]

        async def communicate():
            return b".1.3.6.1.2.1.1.3.0 = 1234\n", None

        return SimpleNamespace(communicate=communicate, returncode=0)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", command)
    with snmp_access.temporary_profile(
        "monitor:" + base64.b64encode(b"test-pass!").decode()
    ) as folder:
        assert asyncio.run(sw.get("127.0.0.1", folder, ["1.3.0"])) == {"1.3.0": "1234"}
    assert not folder.exists()


def test_physical_ports_only(monkeypatch):
    async def read(host, version, oids):
        return dict(zip(oids, labels))

    monkeypatch.setattr(sw, "get", read)
    labels = ["VLAN 1", "OOB"] + [f"1/0/{i}" for i in range(12, 0, -1)]
    assert asyncio.run(sw.identify_ports("127.0.0.1", "3")) == tuple(range(14, 2, -1))
    labels.append("0/2")
    assert not asyncio.run(sw.identify_ports("127.0.0.1", "3"))
    del labels[-2:]
    assert not asyncio.run(sw.identify_ports("127.0.0.1", "3"))


def test_sha512_get(monkeypatch):
    from backend.snmp_sha512 import reader, snmp
    from pysnmp.proto import rfc1905
    import base64

    token = "SHA512:monitor:" + base64.b64encode(b"test-pass!").decode()

    async def command(engine, auth, target, context, *requests, **kwargs):
        assert auth.authentication_protocol == snmp.USM_AUTH_HMAC384_SHA512
        assert auth.security_level == "authNoPriv"
        assert not kwargs["lookupMib"]
        assert len(requests) == 2
        return (
            None,
            0,
            0,
            [
                ((1, 3, 6, 1, 2, 1, 1, 3, 0), 123),
                ((1, 3, 6, 1, 2, 1, 1, 5, 0), rfc1905.NoSuchObject()),
            ],
        )

    monkeypatch.setattr(snmp, "get_cmd", command)

    async def check():
        async with reader("127.0.0.1", token) as get:
            assert await sw.get("127.0.0.1", get, ["1.3.0", "1.5.0"]) == {
                "1.3.0": "123"
            }

    asyncio.run(check())


def test_partial_switch(monkeypatch):
    async def read(host, version, oids):
        if sw.SYSTEM["name"] in oids:
            return {sw.SYSTEM["name"]: "Test"}
        raise TimeoutError()

    monkeypatch.setattr(sw, "get", read)
    monkeypatch.setattr(sw.snmp_access, "credentials", lambda d: "")
    sw.state.cache_clear()
    d = dict(production=7, id=22, host="127.0.0.1",
             options=dict(ifIndices=",".join(map(str, range(1, 13))), linkRequired="1"))
    result = asyncio.run(sw.probe("M4250", d, {}, SimpleNamespace(limit=asyncio.Semaphore(1))))
    assert result["communication"] == "ok"
    assert result["operation"] == "warning"
    assert "uptime" not in result["metrics"]
