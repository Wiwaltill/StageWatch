import asyncio
from backend import switch_links as links


def test_mac_and_lldp_evidence():
    ports = [dict(number=i, ifIndex=i + 10, link=1) for i in range(1, 5)]
    mac = "00:01:02:03:04:05"
    fdb = {(1, 0, 1, 2, 3, 4, i): str(i - 4) for i in range(5, 9)}
    fdb[(1, 0, 1, 2, 3, 4, 10)] = "1"
    bridge = {(i,): str(i + 10) for i in range(1, 5)}
    peer = (10, 2, 1)
    known = {mac: 10, "00:01:02:03:04:06": 20}
    links.match(
        ports,
        fdb,
        bridge,
        {peer: "00:01:02:03:04:06"},
        {peer: "Switch"},
        {peer: "0/9"},
        known,
        set(),
    )
    assert ports[0]["peer"] == "Mehrere MAC-Adressen"
    assert ports[1]["peerName"] == "Switch"
    assert ports[1]["peerPort"] == 9
    assert ports[1]["peer"] == "Switch · Port 9"
    assert not any("observedDevice" in p for p in ports)
    links.match(ports, fdb, bridge, {(1, 1, 1): mac}, {}, {}, known, set())
    assert ports[0]["observedDevice"] == 10


def test_unique_local_identity():
    arp = "? (192.168.1.1) at 0:1:2:3:4:5 on en0"
    device = dict(id=1, kind="Netzwerkgerät", host="192.168.1.1", checks=["Ping"])
    assert links.identities([device], arp) == {"00:01:02:03:04:05": 1}
    assert not links.identities([device, dict(device, id=2)], arp)
    assert not links.identities([device], arp + "\n" + arp.replace(":5 ", ":6 "))


def test_no_ambiguous_stale_or_manual_override():
    d = dict(id=10, production=2, options={})
    p = dict(number=4, observedDevice=10, link=1)
    s = dict(
        id=1,
        production=2,
        switch=None,
        source=None,
        dependencies=[],
        results={"M4250": dict(communication="ok", metrics=dict(ports=[p]))},
    )
    assert links.assignments([s, d]) == {10: (1, "4")}
    assert not links.assignments([s, d, dict(s, id=2)])
    assert not links.assignments([s, dict(d, switch=3)])
    assert not links.assignments([s, dict(d, production=1)])
    assert not links.assignments([dict(s, stale=True), d])
    assert not links.assignments([dict(s, dependencies=[10]), d])


def test_poe_watts_missing_is_not_zero():
    async def read(prefix, oids):
        assert prefix.endswith("15.1.1.1.2.1.")
        return {"1": "0", "2": "4300", "3": "invalid"}

    ports = [dict(number=i, poe=3 if i > 1 else 2) for i in range(1, 5)]
    head = dict(ports=ports, description="M4250-10G2F-PoE+ 10x1G")
    asyncio.run(links.enrich(head, read, [], True, False))
    assert [p.get("poeWatts") for p in ports] == [0, 4.3, None, None]


def test_last_connection_survives_unplug_and_restart(tmp_path):
    import sqlite3
    path = tmp_path / "ports.sqlite"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE preferences(pid,section,value,PRIMARY KEY(pid,section))")
    port = dict(number=2, link=1, observedDevice=6)
    sw = dict(id=1, production=4, checks=["M4250"], results={
        "M4250": dict(communication="ok", metrics={"ports": [port]})})
    old = dict(id=6, name="Receiver", production=4, checks=[], switch=1,
               switch_port="2", portObserved=True)
    dock = dict(old, id=7, name="Dock", portObserved=False)
    items = [sw, old, dock]
    with db:
        links.port_history(db, items, record=True)
        links.port_history(db, items)
        assert sw.pop("lastPorts") == {"2": "Receiver"}
        old["portObserved"], dock["portObserved"] = False, True
        port["observedDevice"] = 7
        links.port_history(db, items, record=True)
        port.update(link=2, observedDevice=None)
        dock["portObserved"] = False
        links.port_history(db, items, record=True)
    db.close()
    db = sqlite3.connect(path)
    links.port_history(db, items)
    assert sw["lastPorts"] == {"2": "Dock"}
    assert db.total_changes == 0
    db.close()


def test_bond_and_vlan_membership(monkeypatch):
    async def output(*args):
        return ("bond key: 0x0001 interfaces: en7 (selected)\n"
                "bond interface: en7 state: 0x3d partner system: 0x8000,02:11:22:33:44:55 "
                "key: 0x0013 port: 0x0006 priority: 0x0080 state: 0x3d")

    class Reader:
        async def table(self, oid, **kwargs):
            return {
                links.LACP+"13": {(6,): "19"},
                links.LACP+"3": {(6,): bytes.fromhex("021122334455")},
                links.LACP+"14": {(6,): "6"},
                links.VLAN+"2.1.4": {(0, 1): b"\x80\x00\x20", (0, 30): b"\x00\x00\x20"},
                links.VLAN+"2.1.5": {(0, 1): b"\x80\x00\x20", (0, 30): b"\x00\x00\x00"},
                links.VLAN+"3.1.1": {(30,): "NDI"},
                "1.3.6.1.2.1.31.1.1.1.1": {(19,): "lag 2"},
            }[oid]

    monkeypatch.setattr(links.discovery, "output", output)
    ports = [dict(ifIndex=1, link=2), dict(ifIndex=6, link=1)]
    asyncio.run(links.port_networks(ports, {(1,): "1", (19,): "19"}, Reader()))
    assert ports[1]["peer"] == "Haupt-Mac · en7" and ports[1]["lag"] == "LAG 2"
    assert ports[1]["vlans"] == [dict(id=1, name="", tagged=False), dict(id=30, name="NDI", tagged=True)]
    assert len(ports[0]["vlans"]) == 1
    assert links.member(b"\x00", 19) is None
