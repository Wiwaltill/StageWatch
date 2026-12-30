import asyncio
from dataclasses import replace
import json
import sqlite3
from types import SimpleNamespace

from backend import local_addresses as local, main
from backend.inventory import Device

SAMPLE = """en0: flags=1<UP>
    ether 02:00:00:00:00:01
    inet 192.168.1.4 netmask 0xffffff00 broadcast 192.168.1.255
    status: active
bond0: flags=1<UP>
    ether 02:00:00:00:00:02
    inet 192.168.5.4 netmask 0xffffff00 broadcast 192.168.5.255
    status: active
vlan2: flags=1<UP>
    ether 02:00:00:00:00:02
    inet 192.168.30.5 netmask 0xffffff00 broadcast 192.168.30.255
    vlan: 30 parent interface: bond0
    status: active
vlan3: flags=1<UP>
    ether 02:00:00:00:00:02
    inet 10.0.0.5 netmask 0xff000000 broadcast 10.255.255.255
    vlan: 40 parent interface: bond0
    status: active
"""


def setup():
    db = sqlite3.connect(":memory:")
    main.initialize(db)
    db.execute("INSERT INTO productions(name,mode) VALUES('Probe','active')")
    main.initialize(db)
    settings = dict(companion="192.168.1.4", companion_port=8000, networks=[
        dict(name="NDI", vlan=30, local_ip="192.168.30.5")])
    db.execute("UPDATE productions SET settings=?", (json.dumps(settings),))
    for name, host, checks, listen in [
        ("Licht", "10.0.0.4", ["Agent · grandMA3"], "10.0.0.5"),
        ("Timecode", "10.0.0.5", ["ArtTimeCode"], "10.255.255.255"),
        ("Fremdgerät", "10.0.0.5", ["Ping"], None),
    ]:
        device = Device(name=name, host=host, production=2, trade="Test",
                        checks=checks, options={"listen_ip": listen} if listen else {})
        db.execute("INSERT INTO devices(config) VALUES(?)", (device.model_dump_json(),))
    db.commit()
    return db


def test_vlan_identity_and_non_routable_addresses():
    links = local.parse(SAMPLE)
    assert len({x.identity for x in links}) == 4
    assert links[0].identity == local.parse(SAMPLE.replace("en0:", "en9:"))[0].identity
    assert links[-1].identity == local.parse(SAMPLE.replace("vlan3:", "vlan8:"))[-1].identity
    assert not local.parse(SAMPLE.replace("status: active", "status: inactive"))
    assert len(local.parse(SAMPLE.replace("10.0.0.5", "169.254.1.2"))) == 3


def test_follow_only_confirmed_addresses_across_restart_and_disconnect():
    db = setup()
    assert not local.reconcile(db, local.parse(SAMPLE))
    assert not local.reconcile(db, [])
    links = local.parse(SAMPLE.replace("10.0.0.5", "10.0.0.9")
                        .replace("192.168.30.5", "192.168.30.9")
                        .replace("192.168.1.4", "192.168.1.9"))
    assert local.reconcile(db, links)
    demo, real = main.productions(db)
    assert demo["settings"]["companion"] == "192.168.1.4"
    assert real["settings"]["companion"] == "192.168.1.9"
    assert real["settings"]["networks"][0]["local_ip"] == "192.168.30.9"
    light, tc, other = main.devices(db)[-3:]
    assert light["host"] == "10.0.0.4" and light["options"]["listen_ip"] == "10.0.0.9"
    assert tc["host"] == "10.0.0.9" and tc["options"]["listen_ip"] == "10.255.255.255"
    assert other["host"] == "10.0.0.5"
    changes = db.total_changes
    assert not local.reconcile(db, links) and db.total_changes == changes
    assert db.execute("SELECT COUNT(*) FROM incidents WHERE device=-510").fetchone()[0] == 3
    links[-1] = replace(links[-1], broadcast="10.0.0.255")
    local.reconcile(db, links)
    assert main.devices(db)[-2]["options"]["listen_ip"] == "10.0.0.255"


def test_ambiguous_moved_manual_and_paused():
    db = setup()
    links = local.parse(SAMPLE)
    local.reconcile(db, links)
    other = replace(links[-1], ip="10.0.0.8")
    assert not local.reconcile(db, links + [other])
    assert not local.reconcile(db, [other, replace(links[-1], identity="other")])
    db.execute("UPDATE productions SET mode='paused' WHERE id=2")
    assert not local.reconcile(db, [other])
    db.execute("UPDATE productions SET mode='active' WHERE id=2")
    db.execute("UPDATE devices SET config=json_set(config,'$.host','10.0.0.77') WHERE json_extract(config,'$.name')='Timecode'")
    local.reconcile(db, [other])
    assert main.devices(db)[-2]["host"] == "10.0.0.77"


def test_refresh_notifies_scheduler_once(monkeypatch):
    state = SimpleNamespace(db=setup(), revision=0, address_sample=None, values={}, pending={})
    links = local.parse(SAMPLE)
    monkeypatch.setattr(local.sys, "platform", "darwin")
    monkeypatch.setattr(local, "read", lambda: links.copy())
    calls = []
    async def run():
        for ip in ("10.0.0.5", "10.0.0.8", "10.0.0.8"):
            links[-1] = replace(links[-1], ip=ip)
            await local.refresh(state, lambda: calls.append(1))
    asyncio.run(run())
    assert calls == [1]


def test_duplicate_mac_and_multiple_addresses_are_not_guessed():
    db = setup()
    links = local.parse(SAMPLE)
    alias = replace(links[-1], ip="10.0.0.8")
    local.reconcile(db, links + [alias])
    assert not local.reconcile(db, [alias])
    local.reconcile(db, links)
    assert not local.reconcile(db, [replace(alias, identity="bond1/vlan/40")])
    assert main.devices(db)[-2]["host"] == "10.0.0.5"


def test_export_history_includes_system_events_without_interface_bindings():
    from backend import lacp, system_metrics, transfer

    db = setup()
    system_metrics.configure(db)
    local.reconcile(db, local.parse(SAMPLE))
    local.reconcile(db, local.parse(SAMPLE.replace("10.0.0.5", "10.0.0.91")))
    lacp.update(db, {2}, lacp.DOWN, 100)
    lacp.update(db, {2}, None, 101)
    data = transfer.export(db, 2, history=True)
    assert b"localIPv4" not in data and b"bond0/vlan" not in data
    events = transfer.validate(data)["incidents"]
    assert {e["device"] for e in events} == {-510, -509}
