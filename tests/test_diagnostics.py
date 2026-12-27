import io, zipfile
from tests.client import TestClient
from backend.main import app


def test_watchdog_and_redaction(tmp_path, monkeypatch):
    async def frozen(state):
        import asyncio

        await asyncio.sleep(1000)

    monkeypatch.setattr("backend.main.monitor", frozen)
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "db"))
    with TestClient(app) as c:
        secret = "PRIVATE-EXAMPLE"
        c.post("/api/productions", json={"name": secret}).raise_for_status()
        with c.websocket_connect("/ws?v=3") as ws:
            assert ws.receive_json()["healthy"]
            assert c.get("/api/health").json()["clients"] == 1
            app.state.last_loop -= 45
            assert not c.get("/api/health").json()["ok"]
            assert not ws.receive_json()["healthy"]
        with zipfile.ZipFile(io.BytesIO(c.get("/api/diagnostics.zip").content)) as z:
            assert "system.json" in z.namelist()
            for f in z.namelist():
                assert secret.encode() not in z.read(f)
                assert b"password" not in z.read(f)


def test_database_busy_recovers(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "busy"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    with TestClient(app) as c:
        lock = sqlite3.connect(path)
        lock.execute("BEGIN EXCLUSIVE")
        assert c.get("/api/health").json()["ok"] is False
        lock.rollback()
        lock.close()
        assert c.get("/api/health").json()["database"] is True


def test_long_history_and_openapi(monkeypatch, tmp_path):
    import sqlite3

    path = tmp_path / "history"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    with TestClient(app) as c:
        db = sqlite3.connect(path)
        with db:
            db.execute(
                "INSERT INTO incidents(production,level,start,end) VALUES(1,'critical',1,2)"
            )
            db.executemany(
                "INSERT INTO incidents(production,level,start,end) VALUES(1,'warning',1,?)",
                [(n,) for n in range(2, 1102)],
            )
        db.close()
        with c.websocket_connect("/ws?v=3") as ws:
            events = ws.receive_json()["incidents"]
            assert any(r["id"] == 1 for r in events)
            assert len([r for r in events if r["end"]]) == 1001
        assert len(c.get("/api/history/1?before=102").json()) == 100
        assert c.get("/api/history/2").json() == []
        assert "/api/health" in c.get("/api/openapi.json").json()["paths"]
