"""Round-trip production settings through the same HTTP and role boundary as the UI."""

import copy
import importlib.util
import json
import sqlite3

import pytest
from fastapi import FastAPI

from backend import access, main, phases, system_metrics, transfer
from backend.inventory import Device
from tests.client import TestClient

WIDGETS = importlib.util.find_spec("backend.widgets") is not None


@pytest.fixture
def setup(monkeypatch):
    app = FastAPI()
    db = sqlite3.connect(":memory:", check_same_thread=False)
    app.state.db = db
    main.initialize(db)
    system_metrics.configure(db)
    access.initialize(app.state)
    access.install(app)
    transfer.install(app)
    changes = []
    monkeypatch.setattr(main, "changed", lambda: changes.append(True))
    with db:
        pid = db.execute(
            "INSERT INTO productions(name,mode) VALUES('Show','active')"
        ).lastrowid

        def add(name, **kwargs):
            d = Device(name=name, trade="Show", production=pid, **kwargs)
            return db.execute(
                "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
            ).lastrowid

        anchor = add("Switch", host="192.0.2.1", checks=["Ping"], segment="LAN")
        source = add("Stream", kind="Netzwerkstream", dependencies=[anchor])
        sink = add(
            "Decoder",
            switch=anchor,
            source=source,
            profile="Decoder",
            options={
                "ndiName": "FOH (Test)", "ndiFps": "25",
                "token": "REDACT_ME",
                "snmpCommunity": "REDACT_ME",
            },
            variables={"api_key": "REDACT_ME", "source": "source_name"},
        )
        db.execute(
            "UPDATE productions SET settings=? WHERE id=?",
            (
                json.dumps(
                    dict(
                        networks=[
                            dict(name="LAN", anchor=anchor, local_ip="192.0.2.2")
                        ],
                        layout={anchor: [10, 20], sink: [5, 6], "998": [9, 9]},
                    )
                ),
                pid,
            ),
        )
        phases.ensure(db, pid, True)
        plan = phases.load(db, pid)["plan"]
        plan["phases"][2]["rules"] = {
            f"d:{sink}": [dict(key="optional")],
            f"pre:d:{source}": [dict(key="age", value="20")],
            "d:998": [dict(key="optional")],
            "g:Show": [dict(key="link")],
        }
        db.execute(
            "UPDATE operations SET active='3',plan=?,demand=1 WHERE pid=?",
            (json.dumps(plan), pid),
        )
        system = system_metrics.Settings()
        system.limits["cpu"].warning = 61
        db.execute(
            "INSERT INTO system_settings(pid,settings) VALUES(?,?)",
            (pid, system.model_dump_json()),
        )
        if WIDGETS:
            dashboard = dict(
                active="A",
                locked=True,
                layouts=[
                    dict(
                        name="A",
                        widgets=[
                            dict(kind="Gerät", target=str(sink), size=1),
                            dict(kind="Messwert", target=f"{source}:fps", size=2),
                            dict(kind="Gerät", target="998", size=1),
                        ],
                    )
                ],
            )
            db.execute(
                "INSERT INTO preferences VALUES(?,'dashboard',?)",
                (pid, json.dumps(dashboard)),
            )
        db.execute(
            "INSERT INTO preferences VALUES(?,'credentials','REDACT_ME')", (pid,)
        )
        db.executemany(
            "INSERT INTO incidents(production,device,name,level,reason,start,end) VALUES(?,?,'Test','warning','Netz',10,?)",
            [(pid, sink, 20), (pid, anchor, None), (pid, 998, 25), (pid, -501, 30),
             (pid, -509, 35), (pid, -510, 40)],
        )
    with TestClient(app) as client:
        yield db, client, pid, changes
    db.close()


def test_transfer_history_and_references(setup):
    db, client, pid, changes = setup
    url = f"/api/transfer/{pid}"
    default = client.get(url)
    assert default.status_code == 200 and "incidents" not in default.json()
    assert "REDACT_ME" not in default.text and "accounts" not in default.text
    data = client.get(url + "?history=true").json()
    assert len(data["incidents"]) == 5
    assert client.post("/api/transfer/import?name=SHOW", json=data).status_code == 409
    assert not changes
    r = client.post("/api/transfer/import?name=Kopie", json=data)
    assert r.status_code == 200, r.text
    new = r.json()["id"]
    assert (
        db.execute("SELECT mode FROM productions WHERE id=?", (new,)).fetchone()[0]
        == "draft"
    )
    assert changes == [True]
    items = [x for x in main.devices(db) if x["production"] == new]
    switch, source, sink = items
    assert source["dependencies"] == [switch["id"]]
    assert sink["switch"] == switch["id"] and sink["source"] == source["id"]
    assert sink["variables"] == {"source": "source_name"} and sink["options"] == {
        "ndiName": "FOH (Test)", "ndiFps": "25"
    }
    assert source["id"] not in [x["id"] for x in data["devices"]]
    report = client.get(f"/api/transfer/{new}?history=true").json()
    assert report["settings"]["layout"] == {
        str(switch["id"]): [10, 20],
        str(sink["id"]): [5, 6],
    }
    assert report["settings"]["networks"][0]["anchor"] == switch["id"]
    assert report["system"]["limits"]["cpu"]["warning"] == 61
    assert [i["device"] for i in report["incidents"]] == [sink["id"], 0, -501, -509, -510]
    assert [i["end"] for i in report["incidents"]] == [20, 25, 30, 35, 40]
    if WIDGETS:
        widgets = report["dashboard"]["layouts"][0]["widgets"]
        assert [x["target"] for x in widgets] == [
            str(sink["id"]),
            str(source["id"]) + ":fps",
        ]
        assert report["dashboard"]["locked"]
    plan = phases.load(db, new)
    assert plan["active"] == plan["plan"]["start"] and not plan["demand"]
    assert len(plan["plan"]["tasks"]) == len(data["plan"]["tasks"])
    assert set(plan["plan"]["phases"][2]["rules"]) == {
        "g:Show",
        "pre:d:" + str(source["id"]),
        "d:" + str(sink["id"]),
    }
    assert (
        db.execute("SELECT actor FROM audit WHERE pid=?", (new,)).fetchone()[0]
        == "test"
    )


def test_duplicate_excludes_history_and_preserves_demo_isolation(setup):
    db, client, pid, changes = setup
    for original in (pid, 1):
        r = client.post(f"/api/transfer/{original}/copy?name=Vorlage-{original}")
        assert r.status_code == 200, r.text
        new = r.json()["id"]
        assert not db.execute(
            "SELECT id FROM incidents WHERE production=?", (new,)
        ).fetchall()
        assert tuple(
            db.execute(
                "SELECT demo,mode FROM productions WHERE id=?", (new,)
            ).fetchone()
        ) == ((1, "active") if original == 1 else (0, "draft"))
        assert all(
            (d["checks"] == ["Demo"]) == (original == 1)
            for d in main.devices(db)
            if d["production"] == new
        )
    assert len(changes) == 2


def test_reject_invalid_or_foreign_targets(setup):
    db, client, pid, changes = setup
    add = "/api/transfer/import?name=Rejected"
    original = client.get(f"/api/transfer/{pid}?history=true").json()
    for mutation in [
        lambda x: x.update(version=2),
        lambda x: x.update(mode="active"),
        lambda x: x.update(demo=True),
        lambda x: x["devices"][0].update(production=1),
        lambda x: x["devices"][0].update(profile="Sony"),
        lambda x: x["devices"][0].update(checks=["Demo"]),
        lambda x: x["devices"][0].update(checks=["Ping", "fake"]),
        lambda x: x["devices"][0].update(dependencies=[x["devices"][1]["id"]]),
        lambda x: x["devices"][0].update(dependencies=[1]),
        lambda x: x["devices"][0].update(options={"password": "REDACT_ME"}),
        lambda x: x["devices"][1].update(source=x["devices"][0]["id"]),
        lambda x: x["devices"][1].update(variables={"token": "REDACT_ME"}),
        lambda x: x["devices"][2].update(name="https://user:REDACT_ME@host"),
        lambda x: x["devices"][2].update(id=x["devices"][1]["id"]),
        lambda x: x["settings"]["networks"][0].update(anchor=1),
        lambda x: x["settings"].update(layout={"1234": [1, 2]}),
        lambda x: x["plan"]["phases"][0].update(rules={"d:1": [{"key": "optional"}]}),
        lambda x: x["plan"].update(start="none"),
        lambda x: x["incidents"][0].update(device=1),
        lambda x: x["incidents"][0].update(end=None),
        lambda x: x.update(dashboard={"layouts": []}),
    ]:
        data = copy.deepcopy(original)
        mutation(data)
        r = client.post(add, json=data)
        assert r.status_code == 422 and "REDACT_ME" not in r.text
    assert not changes
    assert db.execute("SELECT COUNT(*) FROM productions").fetchone()[0] == 2


def test_size_encoding_conflicting_keys_and_access(setup, monkeypatch):
    db, client, pid, changes = setup
    monkeypatch.setattr(transfer, "MAX_BYTES", 128)
    url = "/api/transfer/import"
    assert client.post(url, content=b" " * 129).status_code == 413
    for value in (b"{}", b"null", b"\x80", b'{"version":1,"version":2}'):
        assert client.post(url, content=value).status_code == 422
    client.post("/api/logout")
    assert client.get(f"/api/transfer/{pid}").status_code == 401
    assert client.post(f"/api/transfer/{pid}/copy?name=A").status_code == 401
    assert not changes


def test_rollback_on_write_error(setup):
    db, client, pid, changes = setup
    before = main.devices(db)
    with db:
        db.execute(
            "CREATE TRIGGER reject_log BEFORE INSERT ON audit BEGIN SELECT RAISE(ABORT,'aborted'); END"
        )
    assert client.post(f"/api/transfer/{pid}/copy?name=Rollback").status_code == 422
    assert main.devices(db) == before
    assert len(main.productions(db)) == 2
    assert not changes
