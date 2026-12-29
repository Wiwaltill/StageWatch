import asyncio
import struct
from unittest.mock import Mock, patch

import pytest

from backend import atem
from backend.recording import probe, observed
from backend.telemetry import enabled


def block(tag, data=b""):
    return struct.pack(">H2x4s", 8 + len(data), tag) + data


def packet(seq, data=b"", flag=0x800):
    return struct.pack(">HH6xH", flag | (12 + len(data)), 123, seq) + data


def test_subscription():
    async def scenario():
        host = "192.0.2.1"
        device = dict(host=host, checks=["ATEM"], production=1, id=1)
        assert enabled("ATEM", device, {})
        assert not enabled("ATEM ISO", dict(device, host=None), {})
        transport = Mock()
        loop = asyncio.get_running_loop()

        async def open_socket(factory, remote_addr, family):
            assert remote_addr == (host, 9910)
            factory().connection_made(transport)

        with patch.object(loop, "create_datagram_endpoint", open_socket):
            task = asyncio.create_task(probe("ATEM", device, {}, None))
            await asyncio.sleep(0)
            session = atem.sessions[host]
            send = lambda p: session.datagram_received(p, None)
            send(packet(0, bytes([2]) + bytes(7), 0x1000))
            send(packet(1, block(b"PrgI", bytes([0,0,0,7])) +
                        block(b"PrvI", bytes([1,0,0,7]))))
            assert not session.ready.is_set()
            send(packet(2, block(b"InPr", struct.pack(">H20s4s", 7, b"Kamera", b"K")) +
                        block(b"InCm")))
            result = await asyncio.wait_for(task, 1)
            assert result["metrics"] == {"program":"Kamera", "preview2":"Kamera"}
            assert result["communication"] == "ok" and result["signal"] == "unknown"
            send(packet(3, block(b"PrgI", bytes([0,0,0,3]))))
            assert await atem.read(host, True) == {"program":"Quelle 3"}
            send(packet(3))
            assert transport.sendto.call_args_list[0].args == (atem.HELLO,)
            for call in transport.sendto.call_args_list[1:]:
                assert len(call.args[0]) == 12 and call.args[0][:2] == bytes.fromhex("800c")
            send(packet(5))
            assert session.closed and not atem.sessions
            transport.close.assert_called_once()
            task = asyncio.create_task(probe("ATEM", device, {}, None))
            await asyncio.sleep(0)
            atem.reconcile([dict(device, maintenance=True)])
            failed = await task
            assert failed["communication"] == "error" and "program" not in failed["metrics"]

    asyncio.run(scenario())


def run(state, **options):
    with patch("backend.recording.read", return_value=state.snapshot(True)):
        return asyncio.run(probe("ATEM ISO", dict(production=1, id=2, host="192.0.2.2",
                                                  options=options), {}, None))


def test_iso():
    observed.cache_clear()
    state = atem.State()
    assert run(state)["metrics"]["recording"] == "unknown"
    state.update(b"RTMS", struct.pack(">H2xI", 3, 850))
    state.update(b"RTMR", bytes([1, 2, 9, 0, 0]))
    state.update(b"RTMD", struct.pack(">IIH64s", 8, 850, 8, b"A"))
    state.update(b"RMSu", struct.pack(">128xII", 8, 0xffffffff))
    state.update(b"ISOi", bytes([1]))
    result = run(state)
    assert result["metrics"]["recording"] == "true"
    assert result["metrics"]["recording_time_seconds"] == 3729
    assert result["metrics"]["volume"] == "A"
    assert result["metrics"]["iso_enabled"] == "true"
    assert result["operation"] == "unknown"
    assert run(state, minMinutes="15")["operation"] == "warning"
    state.update(b"RTMD", struct.pack(">IIH", 8, 0, 32))
    assert "SSD" in run(state)["metrics"]["Meldungen"][0]
    state.update(b"RTMS", struct.pack(">H", 130))
    assert run(state)["metrics"]["recording"] == "unknown"
    state.update(b"RTMS", struct.pack(">H", 2))
    assert run(state)["metrics"]["recording"] == "false"
    assert "remaining_time_seconds" not in run(state)["metrics"]
    observed.cache_clear()


@pytest.mark.parametrize("flags", [0, 4, 8, 16, 32, 32768])
def test_failure(flags):
    state = atem.State()
    state.update(b"RTMS", struct.pack(">H", flags))
    assert run(state)["operation"] == "error"


def test_no_false_rec():
    from backend.phases import measure, capabilities

    m = dict(recording="true", recording_pending="true")
    src = dict(stamp=100, communication="ok", metrics=m)
    d = dict(checks=["Sony"], results={"Sony": src}, communication="ok")
    assert measure(d, dict(key="rec"), 100) is None
    m["recording_pending"] = "false"
    assert measure(d, dict(key="rec"), 100)
    assert measure(d, dict(key="rec"), 150) is None
    src["communication"] = "error"
    assert measure(d, dict(key="rec"), 101) is None
    assert "ready" not in capabilities({"checks": ["ATEM ISO"]})[0]


def test_iso_duration_between_reports(monkeypatch):
    state = atem.State()
    now = 1000
    monkeypatch.setattr(atem, "time", lambda: now)
    state.update(b"RTMS", b"\0\1")
    assert "recording_time" not in state.snapshot(True)
    state.update(b"RTMR", bytes([0, 3, 35]))
    now += 60
    state.update(b"RTMS", b"\0\1")
    state.update(b"RTMR", bytes([0, 3, 35]))
    assert run(state)["metrics"]["recording_time_seconds"] == 275
    assert state.snapshot(True)["recording_started_at"] == 785
    state.update(b"RTMR", bytes([0, 5, 0]))
    assert state.snapshot(True)["recording_started_at"] == 760
    for flags in (130, 2):
        state.update(b"RTMS", struct.pack(">H", flags))
        assert "recording_time" not in state.snapshot(True)
    state.update(b"RTMS", b"\0\1")
    now += 3
    assert state.snapshot(True)["recording_time"] == "00:00:03"


@pytest.mark.parametrize("flags, status", [
    (0, "Unbekannt"), (1, "Bereit"), (5, "Aktiv"), (8, "Aufnahme"),
    (12, "Aufnahme"), (14, "Unformatiert"), (28, "Unbekannt"),
])
def test_iso_disk_flags(flags, status):
    state = atem.State()
    state.update(b"RMSu", struct.pack(">128xI", 8))
    state.update(b"RTMD", struct.pack(">IIH64s", 8, 850, flags, b"T9"))
    metrics = state.snapshot(True)
    assert metrics["disk_status"] == status
    assert (metrics.get("disk_error") == "true") == bool(flags & 2)
    assert "recording" not in metrics
    state.update(b"RTMD", struct.pack(">IIH", 8, 850, flags | 32))
    assert "disk_status" not in state.snapshot(True)
