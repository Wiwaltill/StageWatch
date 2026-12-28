import asyncio
from backend import timecode_setup as setup
from backend.inventory import Device


def test_only_unique_running_unassigned(monkeypatch):
    for kind in (setup.show.MTC, setup.show.ART):
        hit = dict(kind=kind, host="192.0.2.1", local="192.0.2.2", source="4",
                   label="Quelle", timecode="01:02:03:04")
        hits = [hit]
        async def fake(kinds):
            return hits, []
        monkeypatch.setattr(setup, "discover", fake)
        raw = Device(name=kind, production=1, trade="TC", kind="Timecode-Signal",
                     checks=[kind]).model_dump()
        def run(items):
            changes = {}
            asyncio.run(setup.assign(items, changes, dict(notes=[], rows=[dict(id=1)])))
            return changes
        assert not run({1:raw, 2:raw})
        assert not run({1:dict(raw, maintenance=True)})
        d = run({1:raw})[1]
        assert setup.show.configuration(kind, d.model_dump(mode="json"))[-1] == 4
        assert not run({1:d.model_dump()})
        hits.append(hit)
        assert not run({1:raw})


def test_broadcast_discovery_keeps_live_sender_filter(monkeypatch):
    from ipaddress import IPv4Network
    nets = [IPv4Network("192.0.2.0/24"), IPv4Network("192.0.3.0/31")]
    assert setup.broadcast_addresses(nets) == {"192.0.2.255"}
    target, sender = "192.0.2.255", "192.0.2.212"
    tracks = {}
    class Socket:
        def recvfrom(self, size):
            if not self.packets:
                raise BlockingIOError
            return self.packets.pop(0), (sender, 49172)
    r = object.__new__(setup.show.Receiver)
    r.name = setup.show.ART
    r.bind = r.host = target
    r.source, r.sock, r.track = 0, Socket(), setup.show.Track()
    r.observers = {lambda *args: setup.receive_art(tracks, *args)}
    packet = b"Art-Net\0\x00\x97\0\x0e\0\0"
    r.sock.packets = [packet + bytes([f, 27, 5, 2, 1]) for f in (23, 24)]
    r.receive()
    assert r.track.last is None
    t = tracks[setup.show.ART, sender, target, 6454, 0]
    assert t.data["running"] == "true" and t.data["fps"] == 25
    r.host = sender
    r.sock.packets = [packet + bytes([0, 28, 5, 2, 1])]
    r.receive()
    assert r.track.data["timecode"] == "02:05:28:00"
