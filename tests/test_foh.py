import sqlite3
from types import SimpleNamespace

from backend import phases
from backend import system_metrics as host
from backend.telemetry import sample


def test_foh_history_uses_simultaneous_rates_and_preserves_gaps():
    history = host.History()
    for i, (rx, tx) in enumerate([(200, 1), (10, 300), (None, 70), (0, 0)]):
        history.append(dict(stamp=i * 5, cpu=8, ram=20, net=1, gpu=None, rx=rx, tx=tx))
    data = history.series(10)
    assert [p.get("throughput") for p in data] == [201, 310, None, 0]
    for i in range(4, 800):
        history.append(dict(stamp=i * 5, cpu=4, ram=20, net=1, gpu=None, rx=30, tx=7))
    assert history.series(0)[0]["throughput"] == 310
    assert history.peaks["throughput"] == 310


def test_dashboard_isolates_simulation_and_current_measurements():
    db = sqlite3.connect(":memory:")
    db.executescript(
        """
        CREATE TABLE productions(id INTEGER PRIMARY KEY,demo INTEGER,mode TEXT);
        INSERT INTO productions VALUES (1,1,'active'),(2,0,'active'),(3,0,'paused');
        """
    )
    history = host.History()
    state = SimpleNamespace(db=db, host_history={2: history, 3: history})
    empty = host.dashboard_data(state, 2, 10)
    assert not empty["demo"] and not empty["chart"] and empty["sample"] is None
    demo = host.dashboard_data(state, 1, 10)
    assert demo["demo"] and demo["sample"] == demo["chart"][-1]
    assert 0 <= demo["now"] - demo["sample"]["stamp"] < host.INTERVAL
    assert demo["sample"]["stamp"] - demo["chart"][0]["stamp"] == 600
    assert len(host.demo_series(10**9, 100000)) <= 360
    assert not history.raw
    for i in range(720):
        history.append(
            dict(
                stamp=i * 5,
                cpu=i % 2,
                ram=20,
                net=1,
                gpu=None,
                rx=150 if i % 2 == 0 else 0,
                tx=30,
            )
        )
    result = host.dashboard_data(state, 2, 60)
    assert not result["demo"]
    assert result["sample"]["throughput"] == 30
    assert result["chart"][-1]["throughput"] == 180
    paused = host.dashboard_data(state, 3, 10)
    assert not paused["demo"] and not paused["chart"] and paused["sample"] is None
    db.close()


def test_demo_show_uses_only_available_demo_sources():
    def device(name, check="Demo", comm="ok", stale=False):
        return dict(
            name=name,
            checks=[check],
            maintenance=False,
            stale=stale,
            results={check: sample("ok", comm, "ok")},
        )

    for name in phases.DEMO_RECORDERS:
        d = device(name)
        cached = d["results"]
        phases.simulate(d, 0)
        assert not cached["Demo"]["metrics"]
        assert d["results"]["Demo"]["metrics"]["recording"] == "true"
        assert d["results"]["Demo"]["metrics"]["recording_time_seconds"].isdigit()
        phases.simulate(d, 6)
        assert d["results"]["Demo"]["metrics"]["recording"] == "false"
        assert "recording_time_seconds" not in d["results"]["Demo"]["metrics"]
        for unavailable in [
            device(name, "Sony"),
            device(name, comm="error"),
            device(name, stale=True),
            dict(device(name), maintenance=True),
        ]:
            phases.simulate(unavailable, 0)
            assert not next(iter(unavailable["results"].values()))["metrics"]
    d = device("Lichtpult")
    phases.simulate(d, 0)
    m = d["results"]["Demo"]["metrics"]
    assert m["fps"] == 25 and m["running"] == "true"
    assert len(m["timecode"]) == 11 and int(m["timecode"][-2:]) < 25


def test_demo_scene_requires_explicit_active_demo_production():
    from backend.main import devices, initialize

    db = sqlite3.connect(":memory:")
    initialize(db)
    db.execute("UPDATE operations SET scene=5")
    for demo, mode in [(0, "active"), (1, "paused"), (1, "active")]:
        # Even a mismatched legacy device with a Demo check cannot inject
        # simulated values into a real production.
        db.execute("UPDATE productions SET demo=?,mode=?", (demo, mode))
        d = next(d for d in devices(db) if d["name"] == "Media Server A")
        d.update(status="unknown", results={}, blocked=[], outage=False, stale=False)
        phases.enrich(db, [d], 1)
        if demo and mode == "active":
            assert d["results"]["Demo"]["metrics"]["recording"] == "true"
        else:
            assert not d["results"]
    db.close()


def test_dashboard_minute_moves_after_six_hours_without_trimming_history():
    history = host.History()
    end = 6 * 3600
    for stamp in range(0, end + 1, 5):
        history.append(dict(stamp=stamp, cpu=5, gpu=None, ram=20, net=1, rx=10, tx=20))
    for now in (end, end + 5):
        if now > end:
            history.append(dict(stamp=now, cpu=6, gpu=None, ram=20, net=2, rx=20, tx=30))
        assert [p["stamp"] for p in history.series(1)] == list(range(now - 60, now + 1, 5))
        assert [p["stamp"] for p in history.series(5)] == list(range(now - 300, now + 1, 5))
        assert history.series(60)[0]["stamp"] < now - 300
