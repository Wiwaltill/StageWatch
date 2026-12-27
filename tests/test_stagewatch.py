import asyncio
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.adapters import ADAPTERS, Reading, check, status
from backend.main import app, devices, initialize, record, rows


@pytest.mark.parametrize(
    "reading,expected",
    [
        (Reading("ok"), "unknown"),
        (Reading("ok", "ok"), "unknown"),
        (Reading("ok", "ok", "ok"), "ok"),
        (Reading("ok", "warning"), "warning"),
        (Reading("error", "warning"), "error"),
    ],
)
def test_levels(reading, expected):
    assert status({"maintenance": False}, reading) == expected
    assert status({"maintenance": True}, reading) == "maintenance"


def test_incident_lifecycle():
    db = sqlite3.connect(":memory:")
    initialize(db)
    d = devices(db)[0]
    for now in (1, 5):
        record(db, d, Reading("error"), now)
    record(db, d, Reading("ok"), 15)
    assert rows(db, "SELECT start,end FROM incidents") == [dict(start=1, end=15)]
    db.close()


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))


def test_management(database):
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name": "Test"}).json()
        d = dict(
            name="A",
            host="127.0.0.1",
            adapter="Ping",
            trade="Audio",
            location="FOH",
            production=pid,
            maintenance=True,
        )
        url = "/api/devices"
        assert c.post(url, json=dict(d, adapter="Demo")).status_code == 400
        assert c.post(url, json=dict(d, host="-v")).status_code == 422
        assert c.post(url, json=dict(d, dependency=1)).status_code == 400
        a = c.post(url, json=d).json()
        b = c.post(url, json=dict(d, name="B", dependency=a)).json()
        assert c.post(f"{url}?id={a}", json=dict(d, dependency=b)).status_code == 400
        assert c.delete(f"{url}/{a}").status_code == 400
        assert c.delete(f"/api/productions/{pid}").status_code == 400
        for device in (b, a):
            assert c.delete(f"{url}/{device}").is_success
        assert c.delete(f"/api/productions/{pid}").is_success


def test_websocket_and_ack(database, monkeypatch):
    async def offline(device):
        return Reading("error")

    monkeypatch.setitem(ADAPTERS, "Demo", offline)
    with TestClient(app) as c:
        with c.websocket_connect("/ws") as ws:
            data = ws.receive_json()
            if not data["incidents"]:
                data = ws.receive_json()
            assert len(data["devices"]) == 16
            assert len(data["incidents"]) == 15
            id = data["incidents"][0]["id"]
            assert c.post(f"/api/ack/{id}").is_success
    with TestClient(app) as c:
        with c.websocket_connect("/ws") as ws:
            assert ws.receive_json()["incidents"][0]["ack"]


def test_timeout(monkeypatch):
    async def timeout(device):
        raise asyncio.TimeoutError()

    monkeypatch.setitem(ADAPTERS, "Ping", timeout)
    assert asyncio.run(check(dict(adapter="Ping", maintenance=False))) == Reading(
        "error"
    )


def test_tcp(monkeypatch):
    class Writer:
        def close(self):
            pass

        async def wait_closed(self):
            pass

    async def connect(host, port):
        assert (host, port) == ("127.0.0.1", 443)
        return None, Writer()

    monkeypatch.setattr(asyncio, "open_connection", connect)
    assert asyncio.run(
        check(dict(adapter="TCP", maintenance=False, host="127.0.0.1", port=443))
    ) == Reading("ok", "ok")
