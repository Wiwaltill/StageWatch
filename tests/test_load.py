import asyncio
import sqlite3

import pytest

from backend.main import devices
from backend import adapters
from bench import load


def test_simulation_is_disposable(tmp_path):
    path = tmp_path / "demo.sqlite"
    load.seed(path, 50)
    with pytest.raises(FileExistsError):
        load.seed(path, 500)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        assert (
            db.execute(
                "SELECT COUNT(*) FROM productions WHERE demo=1 AND mode='active'"
            ).fetchone()[0]
            == 1
        )
        data = devices(db)
        assert len(data) == 50
        assert all(d["checks"] == ["Demo"] and not d["host"] for d in data)
    finally:
        db.close()


def test_stream_observer_counts_snapshots_and_recovery(monkeypatch):
    stamps = iter([10.0, 11.0, 11.25])
    monkeypatch.setattr(load.time, "monotonic", lambda: next(stamps))
    stream = load.Stream()
    stream.frame('{"devices":[{},{}]}')
    stream.reconnecting = 11.1
    stream.frame("{}")
    assert stream.recovery is None
    stream.frame('{"devices":[{}]}')
    assert stream.recovery == 150 and stream.max_gap == 1
    assert (stream.max_devices, stream.snapshots, stream.frames) == (2, 2, 3)
    assert load.p95([]) is None and load.p95([1, 4, 2]) == 4


def test_fault_injection_uses_independent_device_counts(monkeypatch, tmp_path):
    observed = []
    counters = [0] * 4

    async def probe():
        for key in [10, 11, 10, 20, 10, 20, 10, 10]:
            value = await adapters.ADAPTERS["Demo"]({"id": key})
            observed.append(value.network)

    class LocalProbe:
        def __init__(self, _):
            pass

        def run(self, sockets):
            asyncio.run(probe())

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "load.sqlite"))
    monkeypatch.setitem(adapters.ADAPTERS, "Demo", adapters.demo)
    monkeypatch.setattr(load.uvicorn, "Server", LocalProbe)
    load.server(None, tmp_path / "load.sqlite", counters)
    assert observed == ["ok", "ok", "error", "ok", "ok", "error", "ok", "error"]
    assert counters == [0, 1, 8, 3]
