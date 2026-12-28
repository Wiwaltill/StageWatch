import io
import sqlite3

import pytest
from tests.client import TestClient
from pypdf import PdfReader

from backend import phases as ph
from backend.main import app, initialize
from backend.inventory import Device
from backend.telemetry import sample


@pytest.fixture
def database(tmp_path, monkeypatch):
    path = tmp_path / "show.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    return path


def post(c, rev, action, **kw):
    return c.post("/api/ops/1", json=dict(rev=rev, action=action, **kw))


def test_two_clients_and_restart(database):
    with TestClient(app) as c:
        with c.websocket_connect("/ws?v=2") as a, c.websocket_connect("/ws?v=2") as b:
            for ws in (a, b):
                assert ws.receive_json()["productions"][0]["ops"]["active"] == "0"
            assert post(c, 0, "switch", target="3").status_code == 400
            assert post(c, 0, "switch", target="3", confirm=True).is_success
            assert post(c, 0, "switch", target="1", confirm=True).status_code == 400
            for ws in (a, b):
                assert ws.receive_json()["productions"][0]["ops"]["active"] == "3"
        for i, k in enumerate(["4", "3", "4", "3"], 1):
            assert post(c, i, "switch", target=k, confirm=True).is_success
    with TestClient(app) as c:
        with c.websocket_connect("/ws") as ws:
            o = ws.receive_json()["productions"][0]["ops"]
            assert o["active"] == "3" and len(o["changes"]) == 5
            o["plan"]["phases"].pop(3)
            assert post(c, 5, "plan", plan=o["plan"]).status_code == 400


def test_history_and_report(database):
    with TestClient(app) as c:
        plan = ph.defaults(False)
        plan["tasks"] = [dict(id="one", trade="Video", title="Bild", targets=["3"])]
        assert post(c, 0, "plan", plan=plan).is_success
        assert post(c, 1, "scene", scene=2).is_success
        n = post(c, 2, "start", target="3").json()
        url = f"/api/runs/{n}"

        def change(action, version=0, **v):
            return c.post(url, json=dict(action=action, version=version, **v))

        assert change("finish").status_code == 400
        assert change("manual", task="one", status="Übersprungen").status_code == 400
        assert change(
            "manual", task="one", status="Übersprungen", comment="Ersatz"
        ).is_success
        assert change("finish").status_code == 400
        assert change("retry", 1).is_success
        result = change("finish", 2).json()
        assert result["data"]["manual"][0]["stamp"]
        assert change("retry", 3).status_code == 400
        pdf = c.get(url + "/pdf").content
        assert "Ersatz" in "".join(
            page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages
        )
        next_id = post(c, 2, "start", target="3").json()
        assert (
            c.get(f"/api/runs/{next_id}").json()["data"]["manual"][0]["status"]
            == "Offen"
        )
        post(c, 2, "scene", scene=3)
        assert c.get(url).json() == result
        with c.websocket_connect("/ws") as ws:
            assert ws.receive_json()["productions"][0]["ops"]["active"] == "0"


def camera():
    d = Device(name="Kamera", trade="Video", production=1, checks=["Sony"]).model_dump()
    r = sample(
        "unknown", "ok", "unknown", recording_available="true", recording="false"
    )
    return dict(
        d,
        id=1,
        status="unknown",
        communication="ok",
        results={"Sony": r},
        blocked=[],
        outage=False,
        stale=False,
    )


def test_expectations_and_preflight():
    d = camera()
    d["results"]["Sony"]["stamp"] = 10
    plan = ph.defaults(True)
    p = plan["phases"][3]
    assert ph.evaluate(d, p, plan, 10)["state"] == "Nicht erfüllt"
    assert ph.evaluate(d, p, plan, 10, True)["state"] == "Erfüllt"
    del d["results"]["Sony"]["metrics"]["recording"]
    assert ph.evaluate(d, p, plan, 10)["state"] == "Nicht überprüfbar"
    d["stale"] = True
    assert ph.evaluate(d, p, plan, 10)["state"] == "Veraltet"
    d["blocked"] = ["Switch"]
    assert ph.evaluate(d, p, plan, 10)["state"] == "Folgefehler"
    for scope, origin in [("*", "Phase"), ("g:Video", "Gewerk"), ("d:1", "Objekt")]:
        p["rules"][scope] = [dict(key="link")]
        assert ph.resolve(d, p, plan, False)[1] == origin


def test_alarm_hysteresis():
    db = sqlite3.connect(":memory:")
    initialize(db)
    d = camera()
    p = ph.defaults(False)["phases"][3]
    o = {"since": 0}
    pending = {}

    def tick(n, state):
        d["assessment"] = dict(state=state, detail="", level="critical")
        ph.alarm(db, d, p, o, n, pending)
        return db.execute(
            "SELECT COUNT(*) FROM incidents WHERE end IS NULL"
        ).fetchone()[0]

    assert not tick(1, "Nicht erfüllt")
    assert not tick(5, "Nicht erfüllt")
    assert tick(11, "Nicht erfüllt") == 1
    db.execute("UPDATE incidents SET ack=12")
    assert tick(13, "Erfüllt") == 1
    assert tick(14, "Nicht erfüllt") == 1
    assert tick(15, "Erfüllt") == 1
    assert not tick(18, "Erfüllt")
    assert not tick(19, "Nicht erfüllt")
    assert tick(23, "Nicht erfüllt") == 1
    assert [r[0] for r in db.execute("SELECT ack FROM incidents")] == [12, None]
    db.close()


def test_scene_isolation_and_phase_log(database):
    with TestClient(app) as c:
        pid = c.post("/api/productions?template=karneval", json={"name": "Test"}).json()
        assert (
            c.post(
                f"/api/ops/{pid}", json=dict(rev=0, action="scene", scene=3)
            ).status_code
            == 400
        )
        assert post(c, 0, "scene", scene=7).is_success
        assert post(c, 1, "switch", target="1", confirm=True).is_success
        with c.websocket_connect("/ws") as ws:
            data = ws.receive_json()
        event = next(
            e for e in data["incidents"] if e["name"] == "Core Switch" and not e["end"]
        )
        assert c.post(f'/api/mute/{event["id"]}?minutes=5').is_success
        assert post(c, 2, "switch", target="6", confirm=True).is_success
        with c.websocket_connect("/ws") as ws:
            data = ws.receive_json()
        closed = next(e for e in data["incidents"] if e["id"] == event["id"])
        assert closed["end"] and closed["mute"] and "Abbau" in closed["closure"]
        assert all(
            d["status"] == "unconfigured"
            for d in data["devices"]
            if d["production"] == pid
        )


def test_read_only_live_categories():
    import asyncio
    import httpx
    from backend.telemetry import Round

    async def perform():
        def answer(request):
            assert request.method == "GET"
            return httpx.Response(
                200,
                json=[
                    dict(label=k, enabled=True, status=dict(category=k))
                    for k in ("good", "error", "warning")
                ],
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
            batch = Round(client)
            for key, expected in [
                ("good", "ok"),
                ("error", "error"),
                ("warning", "warning"),
            ]:
                result = await batch.run(
                    "Modul",
                    dict(camera(), instance=key),
                    dict(companion="127.0.0.1", companion_port=8000),
                )
                assert result["communication"] == expected

    asyncio.run(perform())


def test_limits_and_demand():
    d = camera()
    r = d["results"]["Sony"]
    r["metrics"]["battery"] = "18"
    assert ph.measure(d, dict(key="min", metric="battery", value="20"), 0) is False
    assert ph.measure(d, dict(key="max", metric="battery", value="20"), 0) is True
    assert ph.measure(d, dict(key="age", value="5"), r["stamp"] + 6) is False
    plan = ph.defaults(False)
    p = plan["phases"][3]
    d.update(kind="Timecode-Signal", checks=["Modul"], variables={"running": "clock"})
    assert ph.evaluate(d, p, plan, 0)["state"] == "Keine Anforderung"
    assert ph.evaluate(d, p, plan, 0, demand=True)["state"] == "Nicht überprüfbar"


def test_v2_upgrade_preserves_existing_data(database):
    db = sqlite3.connect(database)
    initialize(db)
    original = db.execute("SELECT id,config FROM devices").fetchall()
    db.executescript(
        """
    DROP TABLE operations;
    DROP TABLE runs;
    DROP TABLE transitions;
    DROP TABLE incidents;
    CREATE TABLE incidents(id INTEGER PRIMARY KEY, production INTEGER,device INTEGER,name TEXT, level TEXT,reason TEXT,start INTEGER,end INTEGER,ack INTEGER);
    INSERT INTO incidents VALUES(1,1,1,'Alt','error','Test',1,2,2);
    PRAGMA user_version=2;
    """
    )
    db.close()
    with TestClient(app) as c:
        with c.websocket_connect("/ws") as ws:
            data = ws.receive_json()
            assert data["incidents"][-1]["ack"] == 2
            assert len(data["productions"][0]["ops"]["plan"]["phases"]) == 7
    assert list(database.parent.glob("*.before-v04-*"))
    db = sqlite3.connect(database)
    db.row_factory = sqlite3.Row
    assert original == db.execute("SELECT id,config FROM devices").fetchall()
    db.close()


@pytest.mark.parametrize("check,expected", [
    ("Mac-Prozess", ["process"]),
    ("NDI-Quelle", ["announced"]),
    ("Oberfläche", ["link"]),
    ("Timer-Client", ["link"]),
    ("Ping", ["reach"]),
    ("Magewell", ["link", "input"]),
    ("BirdDog", ["link", "input"]),
    ("NDI-Multiview", ["link", "output"]),
])
def test_automatic_matrix(check, expected):
    d = dict(camera(), checks=[check])
    plan = ph.defaults(True)
    for p in plan["phases"]:
        rules, origin = ph.resolve(d, p, plan, False)
        assert origin == "Automatisch"
        keys = [r["key"] for r in rules]
        if p["base"] in (0, 6):
            assert keys == ["optional"]
        elif p["base"] in (1, 3):
            assert keys == expected
        else:
            assert keys == expected[:1]
        p["rules"]["d:1"] = [{"key": "optional"}]
        assert ph.resolve(d, p, plan, False) == ([{"key": "optional"}], "Objekt")


@pytest.mark.parametrize("check,metric,yes,no", [
    ("Mac-Prozess", "Prozess", "läuft", "nicht gestartet"),
    ("NDI-Quelle", "announced", True, False),
])
def test_auto_matrix_evidence(check, metric, yes, no):
    result = sample()
    d = dict(camera(), checks=[check], results={check: result})
    plan = ph.defaults(True)
    p = plan["phases"][3]
    for value, state in [(None, "Nicht überprüfbar"), (yes, "Erfüllt"), (no, "Nicht erfüllt")]:
        result["metrics"][metric] = value
        assert ph.evaluate(d, p, plan, result["stamp"])["state"] == state
    assert ph.evaluate(d, p, plan, result["stamp"] + 3600)["state"] == "Nicht überprüfbar"
