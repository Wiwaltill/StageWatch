import asyncio
from ipaddress import IPv4Network
import sqlite3

import httpx
import pytest
from backend import autosetup as auto
from backend.inventory import Device, Settings
from backend.main import app
from tests.client import TestClient


def device(name, **kwargs):
    return Device(name=name, trade="Test", production=2, **kwargs).model_dump(
        mode="json"
    )


def setup(items, sources, apps=None):
    config = Settings(
        companion="127.0.0.1", companion_port=8000, timer_port=8088
    ).model_dump(mode="json")
    return auto.plan((config, dict(enumerate(items)), 0), sources, [], apps or {})


def test_matching():
    items = [
        device("BirdDog PLAY 1", checks=["Modul"], instance="BirdDog_NDI"),
        device(
            "Blackmagic ATEM SDI Pro ISO", checks=["Modul"], instance="atem_sdi_pro_iso"
        ),
        device("iPad 1", checks=["Timer-Client"]),
        device("Stream Deck XL", checks=["Oberfläche"]),
        device("Elgato Network Dock 1", host="192.168.1.4"),
        device("Haupt-MacBook"),
        device("Super Timecode Converter", kind="Lokale Anwendung", dependencies=[5]),
    ]
    sources = {
        "ATEM": [dict(label="atem_sdi_pro_iso", host="192.168.1.5")],
        "networks": [IPv4Network("192.168.1.0/24")],
        "Companion": [
            dict(label="BirdDog_NDI"),
            dict(label="atem_sdi_pro_iso", status={"category": "error"}),
        ],
        "Timer-Clients": [dict(id=12, name="iPad 1")],
        "Stream Decks": [dict(id="abc", name="Stream Deck XL")],
    }
    changes, report = setup(
        items, sources, {"Super Timecode Converter": {"running": True}}
    )
    assert changes[0].options == {"decoderVia": "companion"}
    assert changes[1].checks == ["ATEM ISO"]
    assert report["rows"][1]["group"] == "ready"
    assert str(changes[1].host) == "192.168.1.5"
    assert changes[2].instance == "12" and changes[3].instance == "abc"
    assert changes[4].checks == ["Ping"] and changes[6].checks == ["Mac-Prozess"]
    for i, d in changes.items():
        items[i] = d.model_dump(mode="json")
    assert not setup(items, sources)[0]


def test_ambiguous_protected_or_custom():
    items = [
        device("iPad 1", checks=["Timer-Client"]),
        device("iPad 2", checks=["Timer-Client"], instance="keep"),
        device("Sony Alpha 7 IV 1", profile="Sony"),
        device("Elgato Network Dock 1", host="192.168.1.1", maintenance=True),
        device("QLab", checks=["Modul"], instance="manual"),
        device("Midas M32R Live"),
        device(
            "Blackmagic ATEM SDI Pro ISO",
            checks=["Modul"],
            instance="atem_sdi_pro_iso",
            variables={"x": "y"},
        ),
    ]
    changes, _ = setup(
        items,
        {
            "Companion": [
                dict(label=x) for x in ["QLAB", "M32", "m32", "atem_sdi_pro_iso"]
            ],
            "Timer-Clients": [dict(name="iPad 1", id=x) for x in ["a", "b"]],
        },
    )
    assert not changes


def test_get_only(monkeypatch):
    calls = []

    async def get(self, url, headers):
        calls.append((url, headers))
        payload = (
            {"devices": []}
            if url.endswith("/state")
            else {"data": []} if "surfaces" in url else []
        )
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    monkeypatch.setattr(auto.local_apps, "detect", lambda: {})
    from backend import surfaces
    config = dict(companion="127.0.0.1", companion_port=8000, timer_port=8088)
    monkeypatch.setitem(surfaces.tokens, "http://localhost:8000", "test")
    asyncio.run(auto.collect(config))
    assert len(calls) == 2 and all(not h for _, h in calls)
    monkeypatch.setitem(surfaces.tokens, "http://127.0.0.1:8000", "test")
    asyncio.run(auto.collect(config))
    assert len(calls) == 6
    assert [url for url, h in calls if h] == [
        "http://127.0.0.1:8000/api/v2/connections/v1?include_config=true",
        "http://127.0.0.1:8000/api/v2/surfaces/v1"
    ]


def test_setup_api(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DISABLE_DISCOVERY","1")
    path = tmp_path / "test.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    calls = []

    async def collect(config):
        calls.append(1)
        return {}, [], {"Wireless Workbench": dict(running=True)}

    monkeypatch.setattr(auto, "collect", collect)
    with TestClient(app) as c:
        pid = c.post("/api/productions?template=karneval", json={"name": "Test"}).json()
        url = f"/api/auto-setup/{pid}"
        assert c.post("/api/auto-setup/1").status_code == 409
        assert c.post(url).status_code == 409 and not calls
        c.post(f"/api/mode/{pid}?value=active").raise_for_status()
        report = c.post(url).json()
        assert len(report["rows"]) == 46
        assert [x["name"] for x in report["rows"] if x["changed"]] == [
            "Wireless Workbench"
        ]
        assert not any(x["changed"] for x in c.post(url).json()["rows"])
        with sqlite3.connect(path) as db:
            assert (
                db.execute(
                    "select count(*) from audit where action like 'Automatische Einrichtung%'"
                ).fetchone()[0]
                == 1
            )
            db.execute("update operations set active='3' where pid=?", (pid,))
        assert c.post(url).status_code == 409
        c.post("/api/logout")
        assert c.post(url).status_code == 401


def test_converter_legacy_name():
    from backend.local_apps import canonical
    from backend.system_metrics import ALIASES

    for name in ("SuperTimeCode Converter", "Super Timecode Converter"):
        assert canonical(name) == "Super Timecode Converter"
        assert name.lower() in ALIASES["Super Timecode Converter"]


def test_surface_models_and_conflicts():
    deck = device("Stream Deck MK2", checks=["Oberfläche"])
    row = dict(id="deck1", name="Kamera", type="Elgato Stream Deck MK.2")
    def match(items, rows):
        return setup(items, {"Stream Decks": rows})[0]
    assert match([deck], [row])[0].instance == "deck1"
    assert not match([deck, deck], [row])
    assert not match([deck], [row, dict(row, id="deck2")])
    assert not match([dict(deck, instance="manual")], [row])
    assert not match([deck], [dict(row, type="Elgato Stream Deck MK2 Scissor Keys")])


def test_surface_token_pinned_and_only_apply_on_request(tmp_path, monkeypatch):
    from backend import surfaces
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "surface.sqlite"))
    monkeypatch.setenv("STAGEWATCH_DISABLE_DISCOVERY", "1")
    calls = []
    async def read(origin, token):
        calls.append((origin, token))
        return [dict(id="surface-1", name="FOH", type="Elgato Stream Deck XL", isConnected=True)]
    monkeypatch.setattr(surfaces, "read_list", read)
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name":"Test"}).json()
        url = f"/api/surfaces/{pid}"
        data = {"token":"secret-test-only", "origin":"http://127.0.0.1:8000", "assign":True}
        assert c.post(url, json=data).status_code == 409
        c.post(f"/api/settings/{pid}", json={"companion":"127.0.0.1","companion_port":8000}).raise_for_status()
        c.post("/api/devices", json=dict(device("Stream Deck XL", checks=["Oberfläche"]),production=pid)).raise_for_status()
        c.post(f"/api/mode/{pid}?value=active").raise_for_status()
        assert c.post(url,json=dict(data,origin="http://127.0.0.1:9000")).status_code == 409
        assert not calls
        result=c.post(url,json=data)
        assert result.json()["added"] == 1
        assert calls == [(data["origin"], data["token"])]
        assert surfaces.credential(data["origin"]) == data["token"]
        assert data["token"] not in result.text
        assert c.post(url,json=dict(data,token="",assign=False)).json()["added"] == 0
        before = len(calls)
        c.post(url, json=dict(origin=data["origin"], forget=True)).raise_for_status()
        assert len(calls) == before
        assert not surfaces.credential(data["origin"])
        c.post(url, json=data).raise_for_status()
    assert not surfaces.credential(data["origin"])


def test_private_companion_file(tmp_path, monkeypatch):
    from backend import surfaces
    monkeypatch.setenv("HOME", str(tmp_path))
    support = tmp_path / "Library/Application Support"
    support.mkdir(parents=True)
    monkeypatch.setenv("STAGEWATCH_DB", str(support / "StageWatch/stagewatch.sqlite"))
    origin = "http://localhost:8000"
    surfaces.save_credential(origin, "first")
    surfaces.tokens.clear()
    assert surfaces.credential(origin) == "first"
    assert not surfaces.credential(origin + "1")
    folder = surfaces.private_folder()
    path, = folder.iterdir()
    assert folder.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600
    path.chmod(0o644)
    assert not surfaces.credential(origin)
    path.unlink()
    target = tmp_path / "other"
    target.write_text("other")
    target.chmod(0o600)
    path.symlink_to(target)
    assert not surfaces.credential(origin)
    surfaces.save_credential(origin, "replacement")
    assert target.read_text() == "other"
    assert surfaces.credential(origin) == "replacement"
    surfaces.save_credential(origin, "")
    assert not path.exists()


def test_deck_sync(tmp_path, monkeypatch):
    from backend import deck_sync
    from fastapi import HTTPException
    path = tmp_path / "deck.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    monkeypatch.setenv("STAGEWATCH_DISABLE_DISCOVERY", "1")
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name":"Test"}).json()
        c.post(f"/api/settings/{pid}", json={"companion":"127.0.0.1","companion_port":8000}).raise_for_status()
        c.post("/api/devices", json=dict(device("Manuell", checks=["Oberfläche"], instance="manual"),production=pid)).raise_for_status()
        c.post(f"/api/mode/{pid}?value=active").raise_for_status()
    db = sqlite3.connect(path)
    origin = "http://127.0.0.1:8000"

    def sync(rows):
        return deck_sync.reconcile(db, pid, origin, rows, periodic=True)

    a = dict(id="a", type="Elgato Stream Deck XL", isConnected=True)
    b = dict(a, id="b", isConnected=False)
    pool = [a, b, dict(a, id="c", type="Elgato Stream Deck Network Dock"),
            dict(b, id="d", type="ScreenDeck NDI"), dict(a, id="manual"),
            dict(b, id="e", type="ScreenDeck Regie"),
            dict(a, id="f", type="Future Surface"),
            dict(id="g", name="Nur Name", isConnected=False)]
    added, removed = sync(pool)
    assert len(added) == 7 and not removed
    items = auto.snapshot(db, pid)[1]
    assert {items[i]["instance"] for i in added} == set("abcdefg")
    assert all(items[i]["checks"] == ["Oberfläche"] for i in added)
    assert items[added[3]]["name"] == "ScreenDeck NDI"
    assert sync(pool) == ([], [])
    assert sync([b]) == ([], [])
    with pytest.raises(HTTPException):
        sync([b,b])
    assert sync(pool) == ([], [])
    assert sync([b]) == ([], [])
    assert sync([b]) == ([], [added[0], *added[2:]])
    db.execute("UPDATE devices SET config=json_set(config,'$.name','Eigener Name') WHERE id=?", (added[1],))
    assert sync([]) == sync([]) == ([], [])
    assert len(auto.snapshot(db,pid)[1]) == 2

    from ipaddress import IPv4Network
    monkeypatch.setattr(deck_sync, "connected_networks", lambda: [IPv4Network("192.168.1.0/24")])
    dock = dict(a, id="streamdeck:dock", type="Elgato Stream Deck Network Dock")
    original = sync([dock])[0][0]
    dock["integrationType"] = "elgato-stream-deck"
    deck = dict(dock, id="streamdeck:xl", type="Elgato Stream Deck XL")
    other = dict(dock, id="streamdeck:other")
    rows = [dock, deck, other]
    locations = {dock["id"]: "192.168.1.84", deck["id"]: "192.168.1.84", other["id"]: "Local"}
    def refresh():
        return deck_sync.reconcile(db, pid, origin, rows, periodic=True, locations=locations)
    new, removed = refresh()
    assert len(new) == 2 and not removed
    assert refresh() == ([], [])
    items = auto.snapshot(db, pid)[1]
    d = items[original]
    assert d["kind"] == "Netzwerkgerät" and d["host"] == "192.168.1.84"
    assert d["checks"] == ["Ping", "Oberfläche"] and d["options"]["autoPort"] == "1"
    assert d["name"] == "Elgato Network Dock 1"
    assert items[new[0]]["dependencies"] == [original]
    assert items[new[1]]["name"] == "Elgato Network Dock 2"
    assert not items[new[1]]["host"]
    locations[other["id"]] = "192.168.1.84"
    refresh()
    assert not auto.snapshot(db, pid)[1][new[1]]["host"]
    db.close()


def test_display_sync(tmp_path, monkeypatch):
    from backend import timer_sync
    from fastapi import HTTPException
    path = tmp_path / "timer.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    monkeypatch.setenv("STAGEWATCH_DISABLE_DISCOVERY", "1")
    with TestClient(app) as c:
        pid = c.post("/api/productions", json={"name":"Test"}).json()
        c.post(f"/api/settings/{pid}", json={"timer_port":8088}).raise_for_status()
        c.post(f"/api/mode/{pid}?value=active").raise_for_status()
    db = sqlite3.connect(path)
    removed = set()
    monkeypatch.setattr(timer_sync, "removed_ids", lambda port: removed)
    def sync(rows):
        return timer_sync.reconcile(db, pid, 8088, rows)
    a = dict(id="a", name="Foyer", platform="iPad", online=True)
    b = dict(a, id="b", online=False)
    added, deleted, renamed = sync([a,b])
    assert len(added) == 2 and not deleted and not renamed
    assert sync([]) == ([], [], [])
    assert sync([dict(a, online=False), b]) == ([], [], [])
    assert sync([dict(a, name="Bühne"), b])[2] == [added[0]]
    removed.add("a")
    with pytest.raises(ValueError):
        sync([b,b])
    with pytest.raises(HTTPException):
        timer_sync.reconcile(db, pid, 8089, [])
    assert sync([b]) == ([], [added[0]], [])
    db.execute("UPDATE devices SET config=json_set(config,'$.name','Eigener Name') WHERE id=?", (added[1],))
    removed.add("b")
    assert sync([]) == ([], [], [])
    assert len(auto.snapshot(db,pid)[1]) == 1
    db.close()


def test_timer_removals_local_only(tmp_path, monkeypatch):
    from backend import timer_sync
    monkeypatch.setenv("HOME", str(tmp_path))
    support = tmp_path / "Library/Application Support"
    folder = support / "Show Timer"
    folder.mkdir(parents=True)
    path = folder / "session.displays.json"
    path.write_text('{"removed":["a"]}')
    assert not timer_sync.removed_ids(8088)
    monkeypatch.setenv("STAGEWATCH_DB", str(support / "StageWatch/stagewatch.sqlite"))
    assert timer_sync.removed_ids(8088) == {"a"}
    assert not timer_sync.removed_ids(9090)
    path.write_text("{")
    assert not timer_sync.removed_ids(8088)


def test_direct_decoder_setup():
    devices = [device("BirdDog PLAY 1", profile="Decoder", host="192.168.1.201"),
               device("Magewell Pro Convert NDI to SDI", profile="Decoder", host="192.168.1.205"),
               device("BirdDog PLAY 2", profile="Decoder")]
    changes, _ = setup(devices, {"Companion":[dict(label="BirdDog_NDI_2")]})
    assert set(changes) == {0, 1}
    for i, adapter in enumerate(["BirdDog","Magewell"]):
        assert changes[i].checks == [adapter, "Ping"]
        assert changes[i].options["decoderVia"] == "api"


def test_prepared_checks_are_inactive_until_assigned():
    from backend import discovery, phases
    from backend.telemetry import enabled
    devices = [device("Shure QLXD4 12"), device("Netgear AV M4250-10G2F-PoE+ 4"),
               device("MacBook Licht", kind="Rechner"),
               device("grandMA3 onPC", kind="Lokale Anwendung"),
               device("grandMA3 DMX-Key", kind="USB-Gerät"),
               device("Shure QLXD4 8", maintenance=True)]
    changes, report = setup(devices, {})
    assert [d.checks for d in changes.values()] == [
        ["Shure QLXD4"], ["M4250", "Ping"], ["Ping"], ["Agent · grandMA3"], ["Agent · DMX-Key"]]
    assert all(r["group"] == "open" for r in report["rows"])
    for i, d in changes.items():
        devices[i] = d.model_dump(mode="json")
        assert not any(enabled(k, devices[i], {}) for k in d.checks)
    assert not setup(devices, {})[0]
    assert discovery.eligible(devices[0]) and discovery.eligible(devices[1])
    plan = phases.defaults(False)
    rules, _ = phases.resolve(dict(devices[1], id=1), plan["phases"][3], plan, False)
    assert rules == [{"key": "reach"}]


def test_direct_atem_import():
    row = dict(moduleId="bmd-atem", enabled=True, label="Regie",
               config=dict(host="192.0.2.1", extra="ignored"), status={"category": "error"})
    entries = list(auto.atem_addresses([row, dict(row, moduleId="other"),
                                        dict(row, config=dict(host="invalid"))]))
    assert entries == [dict(label="Regie", host="192.0.2.1")]
    items = [device("Blackmagic ATEM 2 M/E Constellation HD", checks=["ATEM"],
                    instance="Regie", dependencies=[1]), device("Companion", checks=["Companion"])]
    assert not setup(items, {"ATEM": entries * 2})[0]
    changes, _ = setup(items, {"ATEM": entries})
    assert changes[0].name == "Regie" and not changes[0].dependencies
    items[0] = changes[0].model_dump(mode="json")
    assert not setup(items, {})[0]
    assert not setup(items, {"ATEM": [dict(entries[0], host="192.0.2.2")]})[0]
