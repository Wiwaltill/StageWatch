"""Controlled transports for six QLXD4s and one M32R. All data synthetic."""

import asyncio
import struct
from types import SimpleNamespace
import pytest

from backend import audio, osc


def batch():
    return SimpleNamespace(limit=asyncio.Semaphore(4), cache={})


def collect(*rows):
    values = {}
    for row in rows:
        audio.shure_report(f"< REP {row} >".encode(), values)
    return audio.radio_result(values)


def test_transmitter_not_receiver():
    result = collect(
        "1 CHAN_NAME {TEST}",
        "1 TX_TYPE UNKN",
        "1 BATT_TYPE LION",
        "1 BATT_BARS 000",
        "1 BATT_CHARGE 087",
    )
    assert result["communication"] == "ok"
    assert result["operation"] == "unknown"
    assert result["metrics"] == dict(channel="TEST", transmitter="UNKN")
    assert collect("1 TX_TYPE UNKN")["communication"] == "error"
    assert (
        collect("DEVICE_ID {Test}", "1 ENCRYPTION_WARNING ON")["operation"] == "warning"
    )


@pytest.mark.parametrize(
    "bars,percent,minutes",
    [("252", "254", "65535"), ("006", "101", "65532"), ("1", "80", "30")],
)
def test_shure_rejects_error_codes(bars, percent, minutes):
    m = collect(
        "DEVICE_ID {Test}",
        "1 TX_TYPE QLXD1",
        "1 BATT_TYPE LION",
        f"1 BATT_CHARGE {percent}",
        f"1 BATT_BARS {bars}",
        f"1 BATT_RUN_TIME {minutes}",
    )["metrics"]
    assert m == dict(receiver="Test", transmitter="QLXD1", chemistry="LION")


def test_no_bars_as_percent_or_mute_guess():
    m = collect(
        "DEVICE_ID {Test}",
        "1 TX_TYPE QLXD2",
        "1 BATT_TYPE ALKA",
        "1 BATT_CHARGE 099",
        "1 BATT_BARS 005",
        "1 TX_MUTE_STATUS OFF",
    )["metrics"]
    assert m["battery_bars"] == 5 and "battery_percent" not in m and "mute" not in m
    m = collect("DEVICE_ID {Test}", "1 TX_TYPE ULXD8", "1 TX_MUTE_STATUS OFF")[
        "metrics"
    ]
    assert m["mute"] == "OFF"
    values = {}
    for packet in [
        b"< SAMPLE 1 ALL AX 116 050 >",
        b"< SAMPLE 1 ALL AX 015 051 >",
        b"bad",
        b"< REP 2 TX_TYPE QLXD2 >",
        b"< REP 1 CHAN_NAME {bad\xff} >",
    ]:
        audio.shure_report(packet, values)
    assert not values
    audio.shure_report(b"< SAMPLE 1 ALL AX 015 009 >", values)
    assert values == dict(antenna="AX", rf=15, audio=9)


def test_six_shure_receivers_and_reconnect(monkeypatch):
    queries = {}
    closed = []
    answers = dict(
        zip(
            audio.QUERIES,
            [
                "{Unit 1  }",
                "{Guest A }",
                "538125",
                "QLXD2",
                "OFF",
                "LION",
                "003",
                "061",
                "00115",
                "OFF",
            ],
        )
    )

    async def open_fake(host, port, **kw):
        assert port == 2202
        queries.setdefault(host, []).append([])
        if host == "192.0.2.6" and len(queries[host]) == 1:
            raise ConnectionRefusedError
        reader = asyncio.StreamReader()

        class Writer:
            def write(self, packet):
                key = packet[6:-2].decode()
                assert packet == f"< GET {key} >".encode() and key in answers
                queries[host][-1].append(packet)
                value = answers[key]
                if key == "1 TX_TYPE" and host == "192.0.2.5":
                    value = "UNKN"
                response = f"< REP {key} {value} >".encode()
                reader.feed_data(response[:5])
                reader.feed_data(response[5:] + b"\r\n")

            async def drain(self):
                pass

            def close(self):
                closed.append(host)

            async def wait_closed(self):
                pass

        return reader, Writer()

    monkeypatch.setattr(asyncio, "open_connection", open_fake)

    async def cycle():
        state = batch()

        def run(n, b):
            return audio.probe(audio.SHURE, {"host": f"192.0.2.{n}"}, {}, b)

        results = await asyncio.gather(*(run(n, state) for n in (1, 2, 3, 4, 5, 6, 1)))
        assert results[0] == results[-1]
        assert len(queries["192.0.2.1"]) == 1
        assert results[4]["communication"] == "ok"
        assert results[5]["communication"] == "error"
        assert (await run(6, batch()))["communication"] == "ok"
        return results[0]["metrics"]

    m = asyncio.run(cycle())
    assert len(closed) == 6
    assert len(queries["192.0.2.5"][0]) == 5
    assert len(queries["192.0.2.1"][0]) == 9
    assert m["frequency"] == "538.125" and m["channel"] == "Guest A"
    assert (
        m["battery_minutes"] == 115
        and m["battery_percent"] == 61
        and m["battery_bars"] == 3
    )


def test_mix_selection_validation():
    assert audio.strips("1, 01, 32", 32) == (1, 32)
    assert audio.strips("", 16) == ()
    for bad in ["0", "33", "1,", "1,2,3,4,5,6,7,8,9", "1/mix/on", "*", "/load"]:
        with pytest.raises(ValueError):
            audio.strips(bad, 32)
    with pytest.raises(ValueError):
        audio.strips("17", 16)


@pytest.mark.parametrize("model", ["M32R", "Other"])
def test_midas_no_args_or_subscriptions(monkeypatch, model):
    requests = []
    closed = []

    async def simulate():
        async def open_fake(factory, remote_addr, family):
            assert remote_addr == ("192.0.2.1", 10023)
            receiver = factory()

            class Transport:
                def close(self):
                    closed.append(True)

                def sendto(self, packet):
                    path, args = osc.decode(packet)
                    requests.append(path)
                    assert not args
                    paths = {
                        audio.SHOW: "Karneval",
                        audio.SLOT: 3,
                        audio.CLOCK: 1,
                        audio.RATE: 0,
                        "/ch/04/config/name": "Bühne",
                        "/ch/04/mix/on": 0,
                        "/bus/01/config/name": "A",
                        "/bus/01/mix/on": 1,
                    }
                    if path == "/xinfo":
                        response = osc.string(",ssss") + b"".join(
                            osc.string(v) for v in ("192.0.2.1", "FOH", model, "test")
                        )
                    elif isinstance(paths[path], str):
                        response = osc.string(",s") + osc.string(paths[path])
                    else:
                        response = osc.string(",i") + struct.pack(">i", paths[path])
                    receiver.datagram_received(b"invalid", remote_addr)
                    receiver.datagram_received(osc.string(path) + response, remote_addr)

            return Transport(), receiver

        monkeypatch.setattr(
            asyncio.get_running_loop(), "create_datagram_endpoint", open_fake
        )
        return await audio.probe(
            audio.MIDAS,
            dict(host="192.0.2.1", options=dict(midas_channels="4", midas_buses="1")),
            {},
            batch(),
        )

    result = asyncio.run(simulate())
    assert closed == [True]
    if model != "M32R":
        assert requests == ["/xinfo"] and result["communication"] == "warning"
        return
    m = result["metrics"]
    assert len(requests) == 9
    assert m["clock"] == "AES50 A" and m["rate"] == "48 kHz" and m["slot"] == 3
    assert m["strips"] == [
        dict(id="/ch/04", name="Bühne", mute=True),
        dict(id="/bus/01", name="A", mute=False),
    ]
    assert result["operation"] == "unknown"


def test_shure_partial_stream(monkeypatch):
    from unittest.mock import AsyncMock, MagicMock

    async def run():
        reader = asyncio.StreamReader()
        reader.feed_data(b"< REP DEVICE_ID {Test} >< REP 1 TX_TYPE QLXD1 >")
        reader.feed_eof()
        writer = MagicMock(drain=AsyncMock(), wait_closed=AsyncMock())
        monkeypatch.setattr(asyncio, "open_connection", AsyncMock(return_value=(reader, writer)))
        return await audio.radio("127.0.0.1", 2202)

    result = asyncio.run(run())
    assert result["communication"] == "ok"
    assert result["metrics"]["receiver"] == "Test"
