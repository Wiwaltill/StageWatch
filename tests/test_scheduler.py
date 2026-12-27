import asyncio
from types import SimpleNamespace
import sqlite3, time
from backend import main


def test_outlier_does_not_hold_other_devices(monkeypatch):
    async def run():
        db = sqlite3.connect(":memory:")
        main.initialize(db)
        state = SimpleNamespace(db=db, values={}, revision=0)
        main.start_scheduler(state)
        items, config = main.targets(state)
        gate = asyncio.Event()

        async def fake(n, d, c):
            if d["id"] == 1:
                await gate.wait()
            if d["id"] == 2:
                raise ValueError("private message")
            if d["id"] == 3:
                return main.sample("error")
            return main.sample("ok", "ok", "ok")

        monkeypatch.setattr(main.Round, "run", staticmethod(fake))
        main.schedule(state, None, items, config)
        await asyncio.wait_for(state.inflight[4], 1)
        assert 4 in state.values and 1 not in state.values
        assert state.values[2][0]["Demo"]["metrics"] == {"Hinweis": "Adapterfehler"}
        assert "private message" not in str(state.logs)
        state.revision += 1
        gate.set()
        await asyncio.gather(*state.inflight.values())
        assert 1 not in state.values and not state.job_times
        db.close()

    asyncio.run(run())


def test_offline_backoff_and_recovery(monkeypatch):
    async def run():
        state = SimpleNamespace(values={}, revision=0)
        main.start_scheduler(state)
        d = {
            "production": 1,
            "id": 2,
            "host": "127.0.0.1",
            "checks": ["Ping"],
            "maintenance": False,
        }

        async def fake(n, d, c):
            return main.sample("error" if failed else "ok")

        monkeypatch.setattr(main.Round, "run", staticmethod(fake))
        for failed, delay in [
            (True, 5),
            (True, 10),
            (True, 20),
            (True, 20),
            (False, 5),
        ]:
            state.due.clear()
            main.schedule(state, None, [d], {1: {}})
            await state.inflight[2]
            assert delay - 1 < state.due[2] - time.monotonic() <= delay

    asyncio.run(run())


def test_invalid_values_do_not_kill_stream(monkeypatch):
    async def run():
        state = SimpleNamespace(values={}, revision=0)
        main.start_scheduler(state)
        d = {
            "production": 1,
            "id": 2,
            "host": "127.0.0.1",
            "checks": ["Ping"],
            "maintenance": False,
        }

        async def fake(n, d, c):
            return main.sample("ok", value=float("nan"))

        monkeypatch.setattr(main.Round, "run", staticmethod(fake))
        main.schedule(state, None, [d], {1: {}})
        await state.inflight[2]
        assert state.values[2][0]["Ping"]["network"] == "unknown"

    asyncio.run(run())
