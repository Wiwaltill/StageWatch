import sqlite3
import secrets
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from backend.main import app


def test_roles(monkeypatch, tmp_path):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "data"))
    url = "http://127.0.0.1"
    auth = dict(name="admin", password=secrets.token_urlsafe(16))
    with TestClient(app, base_url=url, client=("127.0.0.1", 5000)) as c:
        assert c.get("/api/users").status_code == 401
        with pytest.raises(WebSocketDisconnect), c.websocket_connect(
            "ws://127.0.0.1/ws"
        ):
            pass
        assert (
            c.post(
                "/api/setup", headers={"origin": "http://example.org"}, json=auth
            ).status_code
            == 403
        )
        assert c.post("/api/setup", json=auth).is_success
        assert c.post("/api/setup", json=auth).status_code == 403
        assert c.get("/api/users").json() == [dict(name="admin", role="admin")]
        for role in ["operator", "view"]:
            assert c.post(
                "/api/users", json=dict(auth, name=role, role=role)
            ).is_success
        for role in ["operator", "view"]:
            c.post("/api/logout")
            assert c.post("/api/login", json=dict(auth, name=role)).is_success
            assert c.post("/api/ops/1", json={"action": "plan"}).status_code == 403
            assert c.get("/api/users").status_code == 403
            assert c.post("/api/mode/1?value=draft").status_code == 403
            assert c.post("/api/ack/404").status_code == (
                400 if role == "operator" else 403
            )
            with c.websocket_connect("ws://127.0.0.1/ws") as ws:
                assert ws.receive_json()["productions"]
                c.post("/api/logout")
                with pytest.raises(WebSocketDisconnect):
                    ws.receive_json()
    with TestClient(
        app, base_url="http://192.168.10.1", client=("192.168.10.2", 5000)
    ) as c:
        assert c.get("/api/session").status_code == 403
        assert c.post("https://192.168.10.1/api/setup", json=auth).status_code == 403
        assert c.post("https://192.168.10.1/api/login", json=auth).is_success


def test_remember_across_restart(monkeypatch, tmp_path):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "data"))
    auth = dict(name="admin", password=secrets.token_urlsafe(16))

    def client():
        return TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 5000))

    with client() as c:
        assert c.post("/api/setup", json=auth).is_success
        assert "Max-Age" not in c.post("/api/login", json=auth).headers["set-cookie"]
        response = c.post("/api/login", json=dict(auth, remember=True))
        assert "Max-Age=2592000" in response.headers["set-cookie"]
        assert "HttpOnly" in response.headers["set-cookie"]
        token = c.cookies["sw_session"]
        with sqlite3.connect(tmp_path / "data") as db:
            stored = db.execute("SELECT token_hash FROM remembered").fetchone()[0]
        assert len(stored) == 32 and token.encode() != stored

    with client() as c:
        c.cookies.set("sw_session", token, domain="127.0.0.1")
        assert c.get("/api/users").is_success
        assert c.post("/api/logout").is_success
        c.cookies.set("sw_session", token, domain="127.0.0.1")
        assert c.get("/api/users").status_code == 401
        assert c.post("/api/login", json=dict(auth, remember=True)).is_success
        with sqlite3.connect(tmp_path / "data") as db:
            db.execute("UPDATE remembered SET expires=0")
        assert c.get("/api/users").status_code == 401
