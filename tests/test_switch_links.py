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
