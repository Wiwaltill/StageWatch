import asyncio
import json
import time
import sqlite3

from backend import access, osc, qlab_access, show, surfaces
from backend.main import app
from tests.client import TestClient

DEVICE = dict(production=2, id=1, host="127.0.0.1", checks=["QLab OSC"],
              options={}, maintenance=False)
SAVE = dict(action="save", host="127.0.0.1", port="53000", workspace="",
            uid="ws1", passcode="0123")


def test_access(tmp_path, monkeypatch):
    folder = tmp_path / "private"
    monkeypatch.setattr(surfaces, "private_folder", lambda: folder)
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "db"))
    monkeypatch.setattr(qlab_access, "observed", {})

    async def simulated(*args):
        return show.reading()

    monkeypatch.setattr(show, "probe", simulated)
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name": "Test"}).json()
        d = dict(DEVICE, production=pid, name="Test", trade="Test")
        d.pop("id")
        d["id"] = c.post("/api/devices", json=d).json()
        url = f"/api/qlab/{pid}/{d['id']}"
        assert c.post(url, json=SAVE).status_code == 409
        c.post(f"/api/mode/{pid}?value=active").raise_for_status()
        assert c.post(url, json=SAVE).status_code == 409
        key = qlab_access.origin(d)
        qlab_access.observed[key] = ("ws1", "Beispiel", time.monotonic())
        for field in ("port", "host", "uid", "workspace"):
            assert c.post(url, json={**SAVE, field: "other"}).status_code == 409
        for code in ("123", "12345", "０１２３", 1234, None):
            assert c.post(url, json=dict(SAVE, passcode=code)).status_code == 400
        result = c.post(url, json=SAVE)
        assert result.json()["saved"] and "0123" not in result.text
        assert surfaces.credential(key) == "ws1:0123"
        assert next(folder.iterdir()).stat().st_mode & 0o777 == 0o600
        with sqlite3.connect(tmp_path / "db") as db:
            assert "0123" not in db.execute(
                "select config from devices where id=?", (d["id"],)).fetchone()[0]
        assert not c.post(url, json=dict(SAVE, action="forget")).json()["saved"]
        assert not list(folder.iterdir())
        monkeypatch.setattr(access, "loopback", lambda r: False)
        assert c.post(url, json=SAVE).status_code == 403


def test_authentication(monkeypatch):
    key = qlab_access.origin(DEVICE)
    monkeypatch.setattr(qlab_access, "observed", {})
    monkeypatch.setattr(surfaces, "private_folder", lambda: None)
    monkeypatch.setattr(surfaces, "tokens", {key: "ws1:0123"})
    assert not qlab_access.origin(dict(DEVICE, host="192.0.2.3"))
    assert key != qlab_access.origin(dict(DEVICE, options={"qlab_port": "53001"}))
    calls = []
    spaces = [dict(uniqueID="ws1", displayName="Test")]
    responses = {"/workspaces": spaces, "/workspace/ws1/connect": "ok",
                 "/workspace/ws1/currentCueList": "L",
                 "/workspace/ws1/runningCues/shallow": [{"number":"1", "name":"Test"}],
                 "/workspace/ws1/cue/playhead/number": "2",
                 "/workspace/ws1/cue/playhead/name": "Start"}

    async def open_fake(*args, **kwargs):
        reader = asyncio.StreamReader()

        class Writer:
            def write(self, data):
                path, args = osc.decode(data[1:-1])
                assert args == (["0123"] if path.endswith("/connect") else [])
                calls.append(path)
                resolved = path.replace("/cue/playhead/", "/cue/2/")
                reply = json.dumps(dict(address=resolved, status="ok", data=responses[path]))
                reader.feed_data(show.slip(osc.string("/reply"+path) + osc.string(",s") + osc.string(reply)))

            async def drain(self):
                pass

            def close(self):
                pass

            async def wait_closed(self):
                pass

        return reader, Writer()

    monkeypatch.setattr(asyncio, "open_connection", open_fake)

    def read():
        calls.clear()
        result = asyncio.run(show.probe(show.QLAB, DEVICE, {}, None))
        assert "0123" not in json.dumps(result)
        return result

    for reply in ("ok", "ok:", "ok:view"):
        responses["/workspace/ws1/connect"] = reply
        metrics = read()["metrics"]
        assert metrics["Nächste Cue"] == "2" and metrics["Name am Playhead"] == "Start"
        assert calls == list(responses)
        assert surfaces.credential(key) == "ws1:0123"
    spaces[0]["uniqueID"] = "ws2"
    assert read()["communication"] == "warning" and calls == ["/workspaces"]
    spaces[0]["uniqueID"] = "ws1"
    responses["/workspace/ws1/connect"] = "badpass"
    assert read()["communication"] == "warning" and calls == list(responses)[:2]
    assert read()["communication"] == "warning" and calls == ["/workspaces"]
    assert surfaces.credential(key) == "denied"
    assert qlab_access.configure(DEVICE, dict(SAVE, action="status"), True)["rejected"]

    for reply in ("okay", "error", None, {"unexpected": True}):
        qlab_access.configure(DEVICE, SAVE, True)
        responses["/workspace/ws1/connect"] = reply
        assert read()["communication"] == "warning" and calls == list(responses)[:2]
        status = qlab_access.configure(DEVICE, dict(SAVE, action="status"), True)
        assert status["unconfirmed"] and not status["rejected"]
        assert "0123" not in json.dumps(status)
        assert read()["communication"] == "warning" and calls == ["/workspaces"]

    surfaces.save_credential(key, "rejected")
    assert qlab_access.configure(DEVICE, dict(SAVE, action="status"), True)["unconfirmed"]
    assert read()["communication"] == "warning" and calls == ["/workspaces"]
    qlab_access.configure(DEVICE, SAVE, True)
    responses["/workspace/ws1/connect"] = "ok:"
    assert read()["metrics"]["Nächste Cue"] == "2"


def test_playhead_reply_scope():
    path = "/workspace/ws1/cue/playhead/"
    resolved = "/workspace/ws1/cue/0.1/"
    assert show.reply_matches(path + "number", dict(address=resolved + "number", data="0.1"))
    reply = dict(address=resolved + "name", data="Intro")
    assert show.reply_matches(path + "name", reply, "0.1")
    assert not show.reply_matches(path + "name", reply, "0.2")
    assert not show.reply_matches(path.replace("ws1", "ws2") + "name", reply, "0.1")
    assert not show.reply_matches(path + "number", reply)
    assert not show.reply_matches("/workspace/ws1/connect", reply)
