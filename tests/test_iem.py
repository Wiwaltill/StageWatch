import asyncio
from unittest.mock import MagicMock
import pytest
from backend import iem
from backend.check_defaults import prepared_checks
from backend.telemetry import Round, enabled


def test_legacy_iem_get_only(monkeypatch):
    async def run():
        loop = asyncio.get_running_loop()
        sent = []
        replies = iter(
            [
                "Mode 1",
                "Frequency 598200 15 1",
                "Mute 0",
                "Name Test",
                "FirmwareRevision 1.2.0",
            ]
        )

        async def send(sock, data):
            sent.append(data)

        async def receive(sock, size):
            return (next(replies) + "\r").encode()

        with monkeypatch.context() as patch:
            patch.setattr(iem.socket, "socket", MagicMock())
            patch.setattr(loop, "sock_sendall", send)
            patch.setattr(loop, "sock_recv", receive)
            result = await Round(None).run(iem.CHECKS[0], {"host": "127.0.0.1"}, {})
        assert sent == [
            b"Mode\r",
            b"Frequency\r",
            b"Mute\r",
            b"Name\r",
            b"FirmwareRevision\r",
        ]
        assert result["operation"] == "ok"
        assert result["metrics"]["frequencyMHz"] == 598.2

    asyncio.run(run())


def test_iem_status():
    assert prepared_checks("Sennheiser SR IEM G4 · Test", "Netzwerkgerät") == iem.CHECKS
    assert not enabled(iem.CHECKS[0], {"host": None}, {})
    values = dict(
        Mode="0", Mute="1", Frequency="598200 15 1", Name="Test", FirmwareRevision="1"
    )
    assert iem.parse(values)["operation"] == "warning"
    with pytest.raises(ValueError):
        iem.parse(dict(values, Mute="2"))
