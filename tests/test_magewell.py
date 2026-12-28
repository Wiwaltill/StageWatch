import asyncio
import json
from urllib.parse import parse_qs, urlsplit

import pytest

from backend import magewell as mw, surfaces, access
from backend.main import app
from tests.client import TestClient

HOST = "192.168.1.203"
DEVICE = dict(production=2, id=1, host=HOST, checks=["Magewell"], options={})
SAVE = dict(action="save", user="Admin", password="Admin", host=HOST)


def test_local_access(tmp_path, monkeypatch):
    folder = tmp_path / "private"
    monkeypatch.setattr(surfaces, "private_folder", lambda: folder)
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "db"))
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name": "Test"}).json()
        for i in range(3):
            host = f"192.168.1.{203+i}"
            device = c.post(
                "/api/devices",
                json=dict(
                    production=pid,
                    name=f"Decoder {i}",
                    trade="Video",
                    checks=["Magewell"],
                    host=host,
                ),
            )
            device.raise_for_status()
            url = f"/api/magewell/{pid}/{device.json()}"
            assert c.post(url, json=dict(SAVE, host=host)).json() == dict(
                saved=True, persistent=True
            )
        assert len(list(folder.iterdir())) == 3
        assert all(
            f.stat().st_mode & 0o777 == 0o600 and "Admin:Admin" not in f.read_text()
            for f in folder.iterdir()
        )
        assert c.post(url, json=SAVE).status_code == 409
        assert (
            c.post(url, json=dict(host=host, action="forget")).json()["saved"] is False
        )
        assert len(list(folder.iterdir())) == 2
        monkeypatch.setattr(access, "loopback", lambda request: False)
        assert c.post(url, json=dict(SAVE, host=host)).status_code == 403


def test_sessions(monkeypatch, tmp_path):
    monkeypatch.setattr(surfaces, "private_folder", lambda: tmp_path / "private")
    statuses = iter([37, 0, 0, 0, 37, 0, 0, 37, 36, 37])
    calls = []

    class Connection:
        def __init__(self, host, port, timeout):
            assert (host, port) == (HOST, 80)

        def request(self, method, url, headers):
            assert method == "GET" and urlsplit(url).path == "/mwapi"
            query = parse_qs(urlsplit(url).query)
            if query["method"] == ["login"]:
                assert query["pass"] == ["e3afed0047b08059d0fada10f400c1e5"]
                assert not headers
                calls.append("login")
            else:
                assert query == {"method": ["get-summary-info"]}
                calls.append(headers.get("Cookie"))

        status = 200

        def getresponse(self):
            return self

        def getheader(self, *args):
            return "sid=session; Path=/; HttpOnly"

        def read(self, n):
            return json.dumps(dict(status=next(statuses))).encode()

        def close(self):
            pass

    monkeypatch.setattr(mw, "HTTPConnection", Connection)
    mw.configure(DEVICE, SAVE)
    assert not surfaces.credential(mw.origin(dict(DEVICE, id=2)))

    async def scenario():
        batch = type("Batch", (), {"limit": asyncio.Semaphore(1)})()
        for code in [0, 0, 0, 36, 36]:
            assert await mw.summary(DEVICE, batch) == dict(status=code)

    asyncio.run(scenario())
    cookie = "sid=session"
    assert calls == [
        None,
        "login",
        cookie,
        cookie,
        cookie,
        "login",
        cookie,
        cookie,
        "login",
        None,
    ]
    mw.configure(DEVICE, dict(host=HOST, action="forget"))
    assert mw.origin(DEVICE) not in mw.sessions
