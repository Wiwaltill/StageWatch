import asyncio
import json
import sqlite3
from ipaddress import IPv4Network

import pytest
from fastapi import HTTPException

from backend import autosetup, discovery
from backend.inventory import Device
from backend.main import initialize
from backend.phases import ensure

NETS = {IPv4Network("10.2.0.0/24"): ["en0"], IPv4Network("10.5.0.0/24"): ["en7"]}
MAC = "00:12:34:56:78:9a"


def device(name, **kwargs):
    return Device(production=2, name=name, trade="Test", **kwargs).model_dump(
        mode="json"
    )


def test_arp_interfaces_and_mac():
    cache = discovery.neighbours(
        """
? (10.2.0.2) at 0:12:34:56:78:9a on en0 ifscope [ethernet]
? (10.5.0.3) at 0:12:34:56:78:9b on en7 ifscope [ethernet]
? (10.5.0.4) at 0:12:34:56:78:9b on en0
? (10.5.0.5) at (incomplete) on en7
? (10.5.0.6) at 0:12:34:56:78:9c on en7
? (10.5.0.7) at ff:ff:ff:ff:ff:ff on en7
""",
        NETS,
        {"10.5.0.6"},
    )
    assert set(cache) == {"10.2.0.2", "10.5.0.3"}
    item = device("Receiver", options={"discoveryMac": MAC})
    assert discovery.match({1: item}, cache, {}) == {1: ("10.2.0.2", "MAC-Adresse")}
    assert not discovery.match({1: item}, cache, {"receiver": "10.5.0.3"})
    cache["10.5.0.9"] = {MAC}
    assert not discovery.match({1: item}, cache, {})


def test_exclusions():
    for kwargs in (
        dict(maintenance=True),
        dict(host="10.5.0.7"),
        dict(profile="Sony"),
        dict(profile="Hisense"),
        dict(checks=["Modul"]),
        dict(kind="Lokale Anwendung"),
    ):
        assert not discovery.match(
            {1: device("Camera", **kwargs)}, {}, {"camera": "10.5.0.3"}
        )
    assert not discovery.match(
        {1: device("Box"), 2: device("Box")}, {}, {"box": "10.5.0.3"}
    )
    assert not discovery.match(
        {1: device("Box"), 2: device("Box 2", host="10.5.0.3")}, {}, {"box": "10.5.0.3"}
    )
    assert not discovery.local(
        "10.5.0.3", {IPv4Network("10.5.0.0/24"): ["en1", "en2"]}, set()
    )


def test_discovery_only_resolves_known_local_names(monkeypatch):
    monkeypatch.setattr(discovery.sys, "platform", "darwin")
    monkeypatch.delenv("STAGEWATCH_DISABLE_DISCOVERY", raising=False)
    monkeypatch.setattr(discovery, "interfaces", lambda: (NETS, set()))

    async def output(*args):
        return r"""
Dock\0323._http._tcp SRV 0 0 80 box.local. ; foo
Other._http._tcp SRV 0 0 80 other.local.
Rack._http._tcp SRV 0 0 80 bad.example.org.
"""

    async def resolve(host):
        assert host == "box.local."
        return {"10.2.0.8"}

    monkeypatch.setattr(discovery, "output", output)
    monkeypatch.setattr(discovery, "resolve", resolve)
    hits, _ = asyncio.run(discovery.discover({1: device("Dock 3"), 2: device("Rack")}))
    assert hits == {1: ("10.2.0.8", "Bonjour")}


def test_background_assignment_and_show_guard(monkeypatch):
    db = sqlite3.connect(":memory:")
    initialize(db)
    with db:
        db.execute("INSERT INTO productions(id,name,mode) VALUES(2,'Test','active')")
        ensure(db, 2, False)
        db.execute(
            "INSERT INTO devices(id,config) VALUES(90,?)",
            (json.dumps(device("Dock 3")),),
        )
    calls = []

    async def discover(items, observed):
        calls.append(True)
        return discovery.match(items, {}, {"dock 3": "10.2.0.8"}), []

    monkeypatch.setattr(discovery, "discover", discover)

    def run():
        return asyncio.run(autosetup.apply(db, 2, "test", network_only=True))

    autosetup.set_discovery(db, 2, "test", True)
    assert run()["rows"][0]["changed"]
    assert run()["rows"] == []
    item = autosetup.snapshot(db, 2)[1][90]
    assert item["checks"] == ["Ping"] and item["host"] == "10.2.0.8"
    with db:
        db.execute("UPDATE operations SET active='3' WHERE pid=2")
    with pytest.raises(HTTPException):
        run()
    assert len(calls) == 2
    db.close()


def test_follow_mac_without_reusing_claimed_or_ambiguous_ip():
    item = device(
        "Dock",
        host="10.2.0.2",
        checks=["Ping", "Oberfläche"],
        options={"discoveryMac": MAC},
    )
    ip = "10.5.0.3"
    cache = {ip: {MAC}}
    assert discovery.match({1: item}, cache, {}) == {1: (ip, "MAC-Adresse")}
    for change in (
        dict(maintenance=True),
        dict(profile="Sony"),
        dict(host=ip),
        dict(kind="Timecode-Signal"),
        dict(checks=["Modul"]),
    ):
        assert not discovery.match({1: dict(item, **change)}, cache, {})
    for other in (item, device("Other", host=ip)):
        assert not discovery.match({1: item, 2: other}, cache, {})
    assert not discovery.match({1: item}, {ip: {MAC, "00:12:34:56:78:99"}}, {})
    assert not discovery.match({1: item}, {**cache, item["host"]: {MAC}}, {})
    from backend.switch_links import identities

    arp = "? (10.2.0.2) at 0:12:34:56:78:99 on en0"
    assert identities([dict(item, id=1)], arp) == {MAC: 1}


def test_first_contact(monkeypatch):
    from backend.telemetry import sample
    from backend import mac_learning, surfaces, magewell
    import time

    ip = "10.2.0.2"
    d = device("Decoder", host=ip, checks=["Magewell", "Ping"])
    cache = {ip: {MAC}}
    live = {"Ping": sample("ok")}
    values = {90: (live,)}

    def detect(items, observed=cache):
        return list(mac_learning.candidates(items, observed, values, int(time.time())))

    assert not detect({90: d})
    live["Magewell"] = sample("ok", "error", code=37)
    assert detect({90: d})
    assert not detect({90: d, 91: d})
    assert not detect({90: d}, {ip: {MAC}, "10.2.0.3": {MAC}})
    for options in (
        {"discoveryMac": MAC},
        {"learnMac": "0"},
        {"decoderVia": "companion"},
    ):
        assert not detect({90: dict(d, options=options)})
    assert not detect({90: dict(d, maintenance=True)})
    live["Magewell"]["stamp"] -= 61
    assert not detect({90: d})
    assert detect({90: dict(d, checks=["Ping"])})
    live["Magewell"] = sample("ok", "ok")
    db = sqlite3.connect(":memory:")
    initialize(db)
    with db:
        db.execute("INSERT INTO productions(id,name,mode) VALUES(2,'Test','active')")
        ensure(db, 2, False)
        db.execute("INSERT INTO devices(id,config) VALUES(90,?)", (json.dumps(d),))
    autosetup.set_discovery(db, 2, "test", True)

    async def discover(items, observed):
        observed.update(cache)
        return {}, []

    monkeypatch.setattr(discovery, "discover", discover)
    monkeypatch.setattr(surfaces, "tokens", {})
    monkeypatch.setattr(surfaces, "private_folder", lambda: None)
    old = magewell.origin(dict(d, id=90))
    surfaces.save_credential(old, "fixture")

    def run():
        return asyncio.run(
            autosetup.apply(db, 2, "test", network_only=True, readings=values)
        )

    with pytest.raises(RuntimeError):
        with mac_learning.bind_profile(dict(d, id=90), MAC, "Magewell", True):
            raise RuntimeError()
    assert surfaces.credential(old) == "fixture"
    assert run()["rows"][0]["changed"]
    saved = autosetup.snapshot(db, 2)[1][90]
    assert saved["options"]["discoveryMac"] == MAC
    assert not surfaces.credential(old)
    assert (
        surfaces.credential(magewell.origin(dict(saved, id=90, host="10.2.0.7")))
        == "fixture"
    )
    assert not run()["rows"]
    db.close()
