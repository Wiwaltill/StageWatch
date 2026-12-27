import asyncio

import httpx
import pytest

from backend.recording import probe, observed
from backend.telemetry import Round


def run(data, name="ATEM ISO", status="ok", variables=None, options=None):
    def respond(request):
        assert request.method == "GET" and request.url.host == "127.0.0.1"
        path = request.url.path
        if path == "/api/connections":
            return httpx.Response(
                200, json=[dict(label="ATEM", status={"category": status})]
            )
        assert path.startswith("/api/variable/ATEM/") and path.endswith("/value")
        key = path.split("/")[-2]
        return (
            httpx.Response(200, text=data[key]) if key in data else httpx.Response(404)
        )

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            return await probe(
                name,
                dict(
                    id=4,
                    production=2,
                    instance="ATEM",
                    variables=variables or {},
                    options=options or {},
                ),
                dict(companion="127.0.0.1", companion_port=8000),
                Round(client),
            )

    return asyncio.run(scenario())


def test_constellation():
    result = run(dict(pgm1_input="Kamera", pvw2_input="Player"), "ATEM")
    assert result["metrics"]["program"] == "Kamera"
    assert result["metrics"]["preview2"] == "Player"
    for field in ("network", "signal", "operation"):
        assert result[field] == "unknown"
    assert result["communication"] == "ok"


def test_iso():
    data = dict(
        record_active="true",
        record_duration_hms="1:02:09",
        record_disk_volume="A",
        record_remaining_seconds="850",
    )
    result = run(data)
    assert result["metrics"]["recording"] == "true"
    assert result["metrics"]["recording_time_seconds"] == 3729
    assert result["operation"] == "unknown"
    assert run(data, options={"minMinutes": "15"})["operation"] == "warning"
    lost = run(dict(data, record_disk_volume=""))
    assert "SSD" in lost["metrics"]["Meldungen"][0]
    assert run(dict(data, record_active="false"))["metrics"]["recording"] == "false"
    observed.cache_clear()


@pytest.mark.parametrize(
    "key, value",
    [("disk_error", "true"), ("disk_connected", "false"), ("recording_error", "true")],
)
def test_failure(key, value):
    assert run(dict(fault=value), variables={key: "fault"})["operation"] == "error"


def test_incomplete_or_disconnected():
    assert run(dict(record_active="false"))["metrics"]["recording"] == "unknown"
    result = run(dict(record_active="true"), status="error")
    assert "recording" not in result["metrics"]
    assert result["communication"] == "error"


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
