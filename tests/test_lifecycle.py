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
