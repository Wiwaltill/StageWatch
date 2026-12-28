import sqlite3

import pytest

from backend import phases, show
from backend.inventory import Device
from backend.main import initialize
from backend.telemetry import summarize


@pytest.mark.parametrize("kind", [show.MTC, show.ART])
def test_timecode_phase_and_alarm(kind):
    db = sqlite3.connect(":memory:")
    initialize(db)
    plan = phases.defaults(True)
    ops = dict(plan=plan, active="0", since=0, demand=0)
    track = show.Track()
    pending = {}
    base = Device(production=1, name=kind, kind="Timecode-Signal", trade="Video",
                  checks=[kind]).model_dump()

    def assess(now, maintenance=False):
        result = track.snapshot(kind, now)
        result["stamp"] = int(now)
        d = dict(base, id=1, results={kind: result}, blocked=[], outage=False,
                 maintenance=maintenance)
        d.update(summarize(d, d["results"], int(now)))
        phases.timecode_status(d, ops, int(now))
        p = phases.phase(ops)
        d["assessment"] = phases.evaluate(d, p, plan, now, demand=ops["demand"])
        phases.alarm(db, d, p, ops, now, pending)
        return d["status"], d.get("timecodeLabel")

    def alarms():
        return db.execute("SELECT reason FROM incidents WHERE end IS NULL").fetchall()

    assert assess(1) == ("unknown", None)
    track.update((1, 0, 0, 0, 1, 0), 2)
    track.update((1, 0, 0, 1, 1, 0), 2.04)
    assert assess(2.05) == ("ok", "Läuft")
    assert assess(2.05, True) == ("maintenance", None)
    track.update((1, 0, 0, 1, 1, 0), 2.38)
    assert assess(2.4) == ("warning", "Stillstand")
    assert not alarms()
    assert assess(4) == ("unknown", "Kein Empfang")
    ops["active"] = "3"
    assert assess(5) == ("unknown", "Kein Empfang")
    assert not alarms()
    ops["demand"] = 1
    assert assess(20) == ("error", "Signalverlust")
    assert assess(40) == ("error", "Signalverlust")
    assert alarms()[0][0] == "Timecode · Signalverlust"
    ops["active"] = "6"
    assert assess(50) == ("unknown", "Kein Empfang")
    assess(60)
    assert not alarms()
    p = phases.phase(ops)
    p["rules"]["d:1"] = [dict(key="running")]
    assert assess(70) == ("error", "Signalverlust")
    track.update((1, 0, 0, 2, 1, 0), 71)
    track.update((1, 0, 0, 3, 1, 0), 71.04)
    assert assess(71.08) == ("ok", "Läuft")
    db.close()
