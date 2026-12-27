import asyncio
import sqlite3
from types import SimpleNamespace
import httpx
from backend.main import initialize, poll
from backend.inventory import Device


def test_explicit_activity_and_demo_isolation(monkeypatch):
    state = SimpleNamespace(
        db=sqlite3.connect(":memory:"), revision=0, round_id=0, values={}, pending={}
    )
    db = state.db
    initialize(db)
    db.execute("INSERT INTO productions(name) VALUES('Real')")
    initialize(db)
    d = Device(name="A", trade="Ton", production=2, checks=["Ping"], host="127.0.0.1")
    for p in (1, 2):
        db.execute(
            "INSERT INTO devices(config) VALUES(?)",
            (d.model_copy(update={"production": p}).model_dump_json(),),
        )
    calls = []

    async def probe(name, dev, c):
        assert dev["checks"] == ["Demo"] or dev["production"] == 2
        if name == "Ping":
            calls.append(dev["production"])
        from backend.telemetry import sample

        return sample()

    monkeypatch.setattr("backend.main.Round.run", staticmethod(probe))

    async def run():
        async with httpx.AsyncClient() as client:
            for mode in ("draft", "paused", "archived", "active", "paused"):
                db.execute("UPDATE productions SET mode=? WHERE id=2", (mode,))
                await poll(state, client)

    asyncio.run(run())
    assert calls == [2]
    db.close()


def test_escalate_and_ack(monkeypatch, tmp_path):
    import time
    from fastapi.testclient import TestClient
    from backend.main import app
    from backend.phases import alarm

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "local"))
    with TestClient(app) as c:
        db = sqlite3.connect(tmp_path / "local")
        db.row_factory = sqlite3.Row
        d = dict(
            id=990,
            production=1,
            name="unit",
            outage=False,
            blocked=[],
            status="error",
            assessment=dict(state="Nicht erfüllt", level="error", detail="Link"),
        )
        with db:
            for stamp in [100, 109, 110]:
                alarm(
                    db,
                    d,
                    dict(id="test", grace=0, delay=0, name="Test", escalate=10),
                    dict(since=10),
                    stamp,
                    {},
                )
                assert db.execute(
                    "SELECT level FROM incidents WHERE device=990"
                ).fetchone()[0] == ("critical" if stamp == 110 else "error")
        id = db.execute("SELECT id FROM incidents WHERE device=990").fetchone()[0]
        assert c.post("/api/ack-all/1", json={"ids": [id]}).is_success
        assert db.execute("SELECT ack FROM incidents WHERE id=?", (id,)).fetchone()[0]
        assert db.execute("SELECT count(*) FROM audit").fetchone()[0] == 1
        db.close()
