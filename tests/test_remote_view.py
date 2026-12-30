import asyncio
import secrets
import ssl
from pathlib import Path

import httpx
import pytest
import websockets
from fastapi.testclient import TestClient

from backend import remote_view
from backend.main import app


def test_remote_permissions(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    auth = dict(name="admin", password=secrets.token_urlsafe(20))

    async def remote(scope, receive, send):
        if scope.get("scheme") in ("https", "wss"):
            scope["stagewatch.remote"] = True
        await app(scope, receive, send)

    with TestClient(remote, base_url="http://127.0.0.1", client=("127.0.0.1", 5000)) as local:
        local.post("/api/setup", json=auth).raise_for_status()
        local.post("/api/logout")
        assert local.get("/api/health").status_code == 401
        guest = local
        guest.base_url = "https://192.168.1.1"
        with guest.websocket_connect("wss://192.168.1.1/ws") as ws:
            assert ws.receive_json()["productions"]
        assert guest.get("/api/session").json()["guest"]
        guest.get("/api/health").raise_for_status()
        assert guest.get("/api/users").status_code == 403
        assert guest.get("/api/backups").status_code == 403
        assert guest.post("/api/ack-all/1", json={"ids": []}).status_code == 403
        assert guest.post("/api/mode/1?value=draft").status_code == 403
        assert guest.get("/api/health", headers={"origin": "https://example.org"}).status_code == 403
        guest.post("/api/login", json=auth).raise_for_status()
        assert guest.get("/api/session").json()["role"] == "admin"
        guest.post("/api/ack-all/1", json={"ids": []}).raise_for_status()
        guest.post("/api/logout").raise_for_status()
        assert guest.get("/api/session").json()["guest"]
        assert guest.post("/api/ack/1").status_code == 403


@pytest.mark.skipif(not Path("/usr/bin/openssl").exists(), reason="OpenSSL fehlt")
def test_https_listener(tmp_path, monkeypatch):
    async def check():
        async def handler(scope, receive, send):
            assert scope["stagewatch.remote"]
            if scope["type"] == "websocket":
                assert scope["scheme"] == "wss"
                await receive()
                await send({"type": "websocket.accept"})
                await send({"type": "websocket.send", "text": "live"})
                await receive()
            else:
                assert scope["scheme"] == "https"
                await send({"type": "http.response.start", "status": 200, "headers": []})
                await send({"type": "http.response.body", "body": b"ready"})

        loop = asyncio.get_running_loop()
        create = loop.create_server

        async def isolated(protocol, host, port, **kwargs):
            return await create(protocol, "127.0.0.1" if host == "0.0.0.0" else "::1", 0, **kwargs)

        monkeypatch.setattr(loop, "create_server", isolated)
        monkeypatch.setattr(remote_view, "addresses", lambda: ["127.0.0.1", "::1"])
        listener = remote_view.RemoteView(handler, tmp_path, 8766)
        assert await listener.update() == {}
        flag = tmp_path / "remote.enabled"
        flag.touch()
        try:
            assert "remoteURLs" in await listener.update()
            port = listener.servers[0].sockets[0].getsockname()[1]
            ca = (tmp_path / "RemoteTLS/StageWatch.cer").read_bytes()
            trust = ssl.create_default_context(cadata=ca)
            async with httpx.AsyncClient(verify=trust, trust_env=False) as client:
                assert (await client.get(f"https://127.0.0.1:{port}/")).text == "ready"
            async with websockets.connect(f"wss://127.0.0.1:{port}/ws", ssl=trust, proxy=None) as ws:
                assert await asyncio.wait_for(ws.recv(), 3) == "live"
                flag.unlink()
                assert await listener.update() == {}
                await asyncio.wait_for(ws.wait_closed(), 4)
            assert not listener.servers
            flag.touch()
            assert "remoteURLs" in await listener.update()
            assert ca == (tmp_path / "RemoteTLS/StageWatch.cer").read_bytes()
        finally:
            await listener.close()
    asyncio.run(check())


def test_display_ignores_admin_session_and_forbids_writes(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    auth = dict(name="admin", password=secrets.token_urlsafe(20))

    async def gateway(scope, receive, send):
        if scope.get("server", [None])[0] == "192.168.1.1":
            scope["stagewatch.remote"] = True
            scope["stagewatch.display"] = 8766
        await app(scope, receive, send)

    with TestClient(gateway, base_url="http://127.0.0.1", client=("127.0.0.1", 5000)) as client:
        client.post("/api/setup", json=auth).raise_for_status()
        cookie = client.cookies["sw_session"]
        client.base_url = "http://192.168.1.1:8768"
        client.headers.update({"cookie": "sw_session=" + cookie})
        session = client.get("/api/session").json()
        assert session["guest"] and session["role"] == "view" and session["loginPort"] == 8766
        assert not session["local"]
        assert client.get("/api/users").status_code == 403
        assert client.get("/api/health").is_success
        assert client.get("/api/health", headers={"origin": "http://example.org"}).status_code == 403
        for path in ("setup", "login", "logout", "ack/1", "mode/1?value=draft"):
            assert client.post("/api/" + path, json=auth).status_code == 403
        assert client.delete("/api/users/admin").status_code == 403
        with client.websocket_connect("ws://192.168.1.1:8768/ws?v=3") as ws:
            assert ws.receive_json()["productions"]


def test_old_remote_flag_stays_https_only(tmp_path):
    secure = remote_view.RemoteView(app, tmp_path, 8766)
    display = remote_view.RemoteView(app, tmp_path, 8768, login_port=8766)
    flag = tmp_path / "remote.enabled"
    flag.touch()
    assert secure.enabled() and not display.enabled()
    flag.write_bytes(b"display")
    assert secure.enabled() and display.enabled()
    flag.unlink()
    assert not secure.enabled() and not display.enabled()
