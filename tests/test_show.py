"""Synthetic OSC, ArtTimeCode and MTC. No hardware and no external network."""

import asyncio
import errno
import json
import struct
import pytest
from backend import osc, show


def test_osc():
    prefix = osc.string("/x") + osc.string(",ifs")
    assert osc.decode(prefix + struct.pack(">if", 2, 0.5) + osc.string("Köln")) == (
        "/x",
        [2, 0.5, "Köln"],
    )
    for frame in [
        prefix,
        prefix + struct.pack(">if", 1, float("nan")),
        b"/x\0x,\0\0\0",
        osc.message("/x") + bytes(4),
        b"",
    ]:
        with pytest.raises(ValueError):
            osc.decode(frame)
    assert show.slip(b"\xc0\xdb") == b"\xc0\xdb\xdc\xdb\xdd\xc0"


def test_qlab_read_only(monkeypatch):
    queries = []
    spaces = [{"uniqueID": "abc-1", "displayName": "Karneval"}]
    expected = ["/workspaces"] + [
        "/workspace/abc-1/" + name
        for name in (
            "currentCueList",
            "runningCues/shallow",
            "cue/playhead/number",
            "cue/playhead/name",
        )
    ]
    values = dict(
        zip(
            expected, [spaces, "L1", [{"name": "Intro", "number": "1"}], "2", "Einlauf"]
        )
    )

    async def open_fake(host, port, **kw):
        assert port == 53000
        reader = asyncio.StreamReader()

        class Writer:
            def write(self, data):
                path, args = osc.decode(data[1:-1])
                assert not args and path in expected
                queries.append(path)
                resolved = path
                if "/cue/playhead/" in path:
                    if host == "silent":
                        return
                    if host in ("unnumbered", "moved"):
                        uid = "cue-B" if host == "moved" and path.endswith("/name") else "cue-A"
                        resolved = path.replace("/cue/playhead/", f"/cue_id/{uid}/")
                answer = dict(
                    address=resolved,
                    status=(
                        "denied" if host == "locked" and path != "/workspaces" else "ok"
                    ),
                    data=values[path],
                )
                packet = (
                    osc.string("/reply" + path)
                    + osc.string(",s")
                    + osc.string(json.dumps(answer))
                )
                reader.feed_data(show.slip(packet))

            async def drain(self):
                pass

            def close(self):
                pass

            async def wait_closed(self):
                pass

        return reader, Writer()

    monkeypatch.setattr(asyncio, "open_connection", open_fake)

    def read(host="fake", workspace=""):
        queries.clear()
        return asyncio.run(
            show.probe(
                show.QLAB,
                dict(host=host, options={"qlab_workspace": workspace}),
                {},
                None,
            )
        )

    result = read()
    assert result["communication"] == "ok" and result["operation"] == "unknown"
    assert result["metrics"]["Laufende Cues"] == ["1 · Intro"]
    assert result["metrics"]["Aktive Cue-Liste"] == "L1"
    assert result["metrics"]["Nächste Cue"] == "2" and queries == expected
    values[expected[-2]] = ""
    unnumbered = read("unnumbered")
    assert unnumbered["communication"] == "ok" and queries == expected
    assert unnumbered["metrics"]["Nächste Cue"] == "Ohne Nummer"
    assert unnumbered["metrics"]["Name am Playhead"] == "Einlauf"
    for host in ("silent", "moved"):
        partial = read(host)
        assert partial["communication"] == "ok"
        assert partial["metrics"]["Laufende Cues"] == ["1 · Intro"]
        assert "Name am Playhead" not in partial["metrics"]
    assert read("locked")["communication"] == "warning"
    assert read(workspace="wrong")["operation"] == "warning" and queries == expected[:1]
    spaces.append({"uniqueID": "bad/go", "displayName": "Other"})
    assert read()["operation"] == "unknown" and queries == expected[:1]
    assert "Hinweis" in read(workspace="Other")["metrics"] and queries == expected[:1]


def test_art():
    packet = b"Art-Net\0\x00\x97\0\x0e\0\x03\x05\x04\x03\x0a\x01"
    assert show.art(packet, 3) == (10, 3, 4, 5, 1, 0)
    assert show.art(packet, 0) is None
    for data in (
        packet[:-1],
        packet + bytes(1),
        packet[:11] + bytes(1) + packet[12:],
        bytes(19),
    ):
        assert show.art(data, 3) is None
    for h in (1, 10, 11):
        assert show.position(h, 0, 0, 0, 1) == h * 3600 * 25
    assert show.position(0, 1, 0, 2, 2) == 1800
    assert show.position(0, 10, 0, 0, 2) == 17982
    for case in [(0, 1, 0, 1, 2), (24, 0, 0, 0, 1), (0, 0, 0, 25, 1), (0, 0, 0, 0, 4)]:
        with pytest.raises(ValueError):
            show.position(*case)


def test_progress_gap_jump_and_held_code():
    clock = show.Track()
    for i in range(10):
        clock.update((1, 0, 0, 0, 1, 0), i * 0.04)
        assert clock.data.get("running") != "true"
    assert clock.data["running"] == "false"
    assert clock.snapshot(show.ART, 0.4)["operation"] == "unknown"
    clock.update((1, 0, 0, 1, 1, 0), 0.40)
    assert clock.data["running"] == "true"
    clock.update((10, 0, 0, 0, 1, 0), 0.44)
    assert clock.data["jump"] == "Sprung"
    clock.update((1, 0, 0, 0, 1, 0), 0.48)
    assert clock.data["jump"] == "Rücksprung"
    gone = clock.snapshot(show.ART, 1.5)
    assert gone["signal"] == "unknown" and gone["metrics"]["gaps"] == 1
    clock.update((11, 0, 0, 0, 1, 0), 1.6)
    assert "running" not in clock.data and clock.gaps == 1


def test_compare_receive_times_and_mtc():
    mtc = show.Track()
    art = show.Track()
    for i in range(3):
        mtc.update((11, 0, 0, 2 * i, 1, 2), 1 + i * 0.08)
        art.update((11, 0, 0, 2 * i + 3, 1, 0), 1.04 + i * 0.08)
    assert show.compare(mtc.data, art.data) == dict(frames=0.0, ms=0, dt=40)
    for change in (
        dict(rate=2),
        dict(received=2),
        dict(running="false"),
        dict(jumped=1.1),
    ):
        assert show.compare(mtc.data, dict(art.data, **change)) is None


def test_opt_in_and_port_conflict(monkeypatch):
    calls = []

    def busy(key):
        calls.append(key)
        raise OSError(errno.EADDRINUSE, "busy")

    monkeypatch.setattr(show, "Receiver", busy)
    item = dict(id=1, production=2, host="192.0.2.3", options={}, checks=[show.ART])
    try:
        show.reconcile([item])
        item["options"]["listen_ip"] = "0.0.0.0"
        show.reconcile([item])
        item["options"]["listen_ip"] = "192.0.2.2"
        show.reconcile([dict(item, maintenance=True), dict(item, checks=["Demo"])])
        assert calls == []
        show.reconcile([item])
        assert len(calls) == 1 and calls[0][3] == 6454
        assert show.overview(1, 1) == []
        assert "belegt" in show.overview(2, 1)[0]["metrics"]["Hinweis"]
    finally:
        show.reconcile([])
    assert show.overview(2, 1) == []


def test_ma_heartbeat():
    class Fake:
        def __init__(self):
            self.queue = []

        def recvfrom(self, size):
            if not self.queue:
                raise BlockingIOError
            return self.queue.pop()

    r = object.__new__(show.Receiver)
    r.name, r.host, r.track, r.sock = show.MA, "192.0.2.3", show.Track(), Fake()
    payload = (
        osc.string("/stagewatch/ma3") + osc.string(",s") + osc.string("Show|Opener")
    )
    r.sock.queue = [(payload, ("192.0.2.2", 1)), (osc.message("/other"), (r.host, 1))]
    r.receive()
    assert r.track.last is None
    r.sock.queue.append((payload, (r.host, 1)))
    r.receive()
    assert r.track.data["cue"] == "Opener"
    assert r.track.snapshot(show.MA, r.track.last + 0.5)["communication"] == "ok"
    assert r.track.snapshot(show.MA, r.track.last + 4)["communication"] == "unknown"

def test_qlab_internal_id_is_scoped_to_workspace_and_field():
    path = "/workspace/ws1/cue/playhead/number"
    for address in ("/workspace/ws2/cue_id/ABC-123/number",
                    "/workspace/ws1/cue_id/ABC-123/name",
                    "/workspace/ws1/cue_id/A/B/number",
                    "/workspace/ws1/cue_id//number"):
        assert not show.reply_matches(path, {"address": address, "data": ""})
