import asyncio
import json
import sqlite3
import time
from datetime import datetime, timezone

import httpx
import pytest
from tests.client import TestClient

from backend.inventory import Device
from backend.main import app, devices, initialize
from backend.telemetry import Round, causes, sample, summarize

CONFIG = dict(companion="127.0.0.1", companion_port=8000, timer_port=8088)
DEVICE = Device(name="Objekt", production=1, trade="Video", instance="A").model_dump()


def test_migration():
    db = sqlite3.connect(":memory:")
    db.executescript(
        """
    CREATE TABLE productions(id INTEGER PRIMARY KEY,name TEXT,demo INTEGER);
    INSERT INTO productions VALUES(1,'Original',0);
    CREATE TABLE devices(id INTEGER PRIMARY KEY,config TEXT);
    CREATE TABLE incidents(id INTEGER PRIMARY KEY,device INTEGER,end INTEGER,ack INTEGER);
    INSERT INTO incidents VALUES(9,2,20,15);
    """
    )
    for n in (1, 2):
        config = dict(
            name=str(n),
            production=1,
            trade="Audio",
            location="FOH",
            adapter="TCP",
            port=3000,
            host="127.0.0.1",
            dependency=1 if n == 2 else None,
        )
        db.execute("INSERT INTO devices VALUES(?,?)", (n, json.dumps(config)))
    initialize(db)
    initialize(db)
    assert devices(db)[1]["dependencies"] == [1]
    assert devices(db)[1]["checks"] == ["TCP"]
    assert db.execute("SELECT ack FROM incidents").fetchone()[0] == 15
    assert db.execute("PRAGMA user_version").fetchone()[0] == 4
    db.close()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "db"))
    with TestClient(app) as c:
        yield c


def test_template(client):
    pid = client.post(
        "/api/productions?template=karneval", json={"name": "Karneval 2027"}
    ).json()
    with client.websocket_connect("/ws") as ws:
        state = ws.receive_json()
    items = [x for x in state["devices"] if x["production"] == pid]
    assert len(items) == 46
    assert all(not x["host"] and x["status"] == "unconfigured" for x in items)
    assert not any(e["production"] == pid for e in state["incidents"])
    assert len([x for x in items if x["profile"] == "Decoder"]) == 5
    cam = next(x for x in items if x["profile"] == "Sony")
    assert (
        client.post(
            "/api/devices?id=" + str(cam["id"]),
            json=dict(
                DEVICE, production=pid, profile="Sony", checks=["TCP"], host="127.0.0.1"
            ),
        ).status_code
        == 400
    )


def test_network_and_cycles(client):
    pid = client.post("/api/productions", json={"name": "FOH"}).json()
    obj = dict(DEVICE, production=pid, checks=["Ping"])
    url = "/api/devices"
    a, b = [client.post(url, json=dict(obj, name=n)).json() for n in ("A", "B")]
    net = dict(name="Live", anchor=a, interface="en0", vlan=22, routed=True)
    assert client.post(f"/api/settings/{pid}", json=dict(networks=[net])).is_success
    c = client.post(url, json=dict(obj, segment="Live", dependencies=[a, b])).json()
    assert client.post(url + f"?id={a}", json=dict(obj, switch=c)).status_code == 400
    blocked = client.delete(url + f"/{a}")
    assert blocked.status_code == 400
    assert "Objekt (Abhängigkeit)" in blocked.json()["detail"]
    assert "Live (Netzwerkreferenz)" in blocked.json()["detail"]
    assert client.post(f"/api/settings/{pid}", json={}).status_code == 400


def run(handler, *names, d=DEVICE):
    async def perform():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            batch = Round(client)
            return await asyncio.gather(*(batch.run(n, d, CONFIG) for n in names))

    return asyncio.run(perform())


def module(values):
    def handle(req):
        assert (
            req.method == "GET" and req.url.host == "127.0.0.1" and req.url.port == 8000
        )
        if req.url.path == "/api/connections":
            return httpx.Response(
                200, json=[dict(label="A", enabled=True, status=dict(category="ok"))]
            )
        assert req.url.path.startswith("/api/variable/A/")
        key = req.url.path.split("/")[-2]
        return (
            httpx.Response(200, text=values[key])
            if key in values
            else httpx.Response(404)
        )

    return handle


def test_sony_missing_and_stale():
    old = run(
        module(dict(connected="true", last_update="2001-01-01T00:00:00Z")), "Sony"
    )[0]
    assert "battery" in old["metrics"]["Fehlend"]
    assert summarize(DEVICE, {"Sony": old}, time.time())["status"] == "stale"
    fresh = run(
        module(
            dict(
                connected="true",
                last_update=datetime.now(timezone.utc).isoformat(),
                overheating="true",
            )
        ),
        "Sony",
    )[0]
    assert (
        fresh["operation"] == "error" and fresh["metrics"]["Zeitbasis"] == "Schätzung"
    )


def test_hdmi_and_mqtt():
    d = dict(DEVICE, expected="HDMI 1", variables={"power": "tv"})
    result = run(
        module(dict(connection="connected", tv="on", source_name="HDMI 2")),
        "Hisense",
        d=d,
    )[0]
    assert result["operation"] == "warning" and result["signal"] == "unknown"
    result = run(module(dict(connection="disconnected", tv="on")), "Hisense", d=d)[0]
    assert result["communication"] == "error" and result["operation"] == "unknown"


def test_surface(monkeypatch):
    from backend import surfaces
    monkeypatch.setitem(surfaces.tokens, "http://127.0.0.1:8000", "test")

    def handle(req):
        assert req.headers["authorization"] == "Bearer test"
        assert req.url.path == "/api/v2/surfaces/v1/A"
        return httpx.Response(200, json={"data": {"isConnected": False}})

    assert run(handle, "Oberfläche")[0]["communication"] == "error"


@pytest.mark.parametrize("online,expected", [(True, "ok"), (False, "error")])
def test_timer(online, expected):
    calls = []

    def handle(req):
        calls.append(str(req.url))
        return httpx.Response(
            200,
            json=dict(
                devices=[
                    dict(
                        id="A",
                        online=online,
                        needsReload=True,
                        requestIntervalMs=1000,
                        address="private",
                    )
                ],
                show="private",
            ),
        )

    server, client = run(handle, "Show-Timer", "Timer-Client")
    assert calls == ["http://127.0.0.1:8088/api/state"]
    assert "private" not in str([server, client])
    assert client["communication"] == expected and client["operation"] == "warning"


def test_loss():
    def handle(req):
        raise httpx.ConnectError("offline")

    assert all(
        x["communication"] == "error"
        for x in run(handle, "Sony", "Show-Timer", "Companion")
    )


def test_stale_success_and_parent_failure():
    r = sample("ok", "ok", "ok")
    assert summarize(DEVICE, {"app": r}, r["stamp"] + 31)["status"] == "stale"
    a = dict(DEVICE, id=1, network="error", operation="unknown", status="error")
    b = dict(a, id=2, dependencies=[1], segment="Live")
    causes([a, b], {1: {"networks": [dict(name="Live", anchor=1)]}})
    assert b["blocked"] == [a["name"]] and b["outage"] and b["status"] == "unknown"


def test_signal_mapping():
    d = dict(DEVICE, variables={"signal": "valid"})
    assert run(module({"valid": "false"}), "Modul", d=d)[0]["signal"] == "error"
    assert run(module({}), "Modul", d=d)[0]["signal"] == "unknown"


def test_current_disconnect_without_sample():
    r = run(module({"connected": "false"}), "Sony")[0]
    assert summarize(DEVICE, {"Sony": r}, time.time())["status"] == "error"


def test_v2_stream(client):
    with client.websocket_connect("/ws?v=2") as ws:
        first = ws.receive_json()
        assert "incidents" in first
        pid = client.post("/api/productions", json={"name": "Neu"}).json()
        assert any(p["id"] == pid for p in ws.receive_json()["productions"])
        assert set(ws.receive_json()) == {"now"}


def test_os_routing_even_with_legacy_binding(monkeypatch):
    async def connect(host, port, **kwargs):
        assert "local_addr" not in kwargs
        raise ConnectionRefusedError()

    monkeypatch.setattr(asyncio, "open_connection", connect)

    async def probe():
        return await Round(None).run(
            "TCP",
            dict(DEVICE, host="127.0.0.1", segment="Test"),
            dict(networks=[dict(name="Test", local_ip="192.0.2.7")]),
        )

    result = asyncio.run(probe())
    assert result["network"] == "ok" and result["communication"] == "error"


@pytest.mark.parametrize("name", ["Sony", "Hisense"])
def test_companion_operating_evidence_without_direct_network(name):
    from backend.telemetry import VARIABLES

    values = dict.fromkeys(VARIABLES[name], "false")
    values.update(
        connected="true", temperature_status="normal", recording_available="true",
        last_update=datetime.now(timezone.utc).isoformat(), power="on",
        connection="connected",
    )
    d = dict(DEVICE, checks=[name], kind="Companion-Verbindung")
    r = run(module(values), name, d=d)[0]
    now = r["stamp"]
    result = summarize(d, {name: r}, now)
    assert result["status"] == "ok" and result["network"] == "unknown"
    assert summarize(d, {name: r}, now + 31)["status"] == "stale"
    assert summarize(dict(d, maintenance=True), {name: r}, now)["status"] == "maintenance"
    for change, expected in [
        (dict(communication="unknown"), "unknown"),
        (dict(operation="unknown"), "unknown"),
        (dict(metrics={"Fehlend": ["power"]}), "unknown"),
        (dict(operation="warning"), "warning"),
        (dict(communication="error"), "error"),
    ]:
        assert summarize(d, {name: dict(r, **change)}, now)["status"] == expected


def test_partial_evidence_stays_unknown():
    for name, r in [("Ping", sample("ok")), ("Modul", sample("unknown", "ok", "ok"))]:
        d = dict(DEVICE, checks=[name])
        assert summarize(d, {name: r}, r["stamp"])["status"] == "unknown"


def test_timer_offline_only_after_valid_response():
    def handle(req):
        assert req.method == "GET"
        return httpx.Response(200, json={"devices": []})
    result = run(handle, "Timer-Client")[0]
    assert result["metrics"]["online"] is False
    assert result["communication"] == "error"
    failed = run(lambda req: httpx.Response(503), "Timer-Client")[0]
    assert "online" not in failed["metrics"]


def test_partial_timer_rows():
    for row in [{}, {"id": "B"}]:
        rows = [row, {"id": "A", "online": True}]
        results = run(lambda req: httpx.Response(200, json={"devices": rows}),
                      "Show-Timer", "Timer-Client")
        assert all(r["communication"] == "ok" for r in results)
    for row in [{}, {"id": "A"}]:
        r, = run(lambda req: httpx.Response(200, json={"devices": [row]}), "Timer-Client")
        assert r["communication"] == "unknown"


def test_companion_partial_rows_and_variables(monkeypatch):
    from backend import surfaces
    monkeypatch.setattr(surfaces, "credential", lambda base: "test")

    def reply(req):
        path = req.url.path
        if path == "/api/connections":
            return httpx.Response(200, json=[{}, {"label": "A", "status": {"category": "ok"}}])
        if "surfaces" in path:
            return httpx.Response(200, json={"data": {}})
        if "/volume/" in path:
            raise httpx.ReadTimeout("test")
        if "/battery/" in path:
            return httpx.Response(500)
        return module({"connected": "true", "connection": "connected"})(req)

    server, mod, sony, tv, surface = run(reply, "Companion", "Modul", "Sony", "Hisense", "Oberfläche")
    assert all(r["communication"] == "ok" for r in (server, mod, sony, tv))
    assert "battery" in sony["metrics"]["Fehlend"]
    assert "volume" in tv["metrics"]["Fehlend"]
    assert surface["communication"] == "unknown"


def test_disabled_companion_module_skips_variables():
    def reply(req):
        assert req.url.path == "/api/connections"
        return httpx.Response(200, json=[{"label": "A", "enabled": False}])

    for result in run(reply, "Modul", "Sony", "Hisense"):
        assert result["communication"] == "warning"
        assert "deaktiviert" in result["metrics"]["Hinweis"]
        assert result["operation"] == "unknown"
