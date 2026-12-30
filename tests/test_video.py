import asyncio

import httpx
import pytest

from backend import video
from backend.telemetry import Round


def run(name, handler, **opts):
    def get(request):
        assert request.method == "GET" and request.url.host == "127.0.0.1"
        return handler(request)

    async def scenario():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(get), trust_env=False
        ) as client:
            return await video.probe(
                name,
                dict(
                    id=1, production=2, host="127.0.0.1", instance="play", options=opts
                ),
                dict(companion="127.0.0.1", companion_port=8000),
                Round(client),
            )

    return asyncio.run(scenario())


def test_magewell():
    ndi = {
        "connected": True,
        "video-width": 1920,
        "video-height": 1080,
        "video-field-rate": 50.0,
        "name": "A",
        "video-bit-rate": 50000,
    }

    def route(request):
        assert request.url.raw_path == b"/mwapi?method=get-summary-info"
        assert not request.headers.get("Authorization")
        return httpx.Response(
            200,
            json={
                "status": 0,
                "device": {
                    "model": "NDI to HDMI",
                    "serial-no": "private",
                    "output-state": "active",
                },
                "ndi": ndi,
            },
        )

    result = run("Magewell", route, ndiSource="A", ndiFps="50", ndiSize="1920x1080")
    assert result["signal"] == "ok"
    assert result["operation"] == "ok"
    assert "private" not in repr(result)
    assert run("Magewell", route, ndiSource="B")["operation"] == "error"
    assert run("Magewell", route, ndiFps="59.94")["operation"] == "warning"
    assert run("Magewell", route, ndiSize="1280x720")["operation"] == "warning"
    ndi["video-scan"] = "interlaced"
    assert "fps" not in run("Magewell", route)["metrics"]
    ndi["connected"] = False
    assert run("Magewell", route)["signal"] == "error"


def test_api_auth_and_timeout():
    def unavailable(request):
        raise httpx.ReadTimeout("timeout")

    offline = run("BirdDog", unavailable)
    assert offline["communication"] == "error" and offline["network"] == "unknown"
    denied = run("Magewell", lambda req: httpx.Response(200, json={"status": 37}))
    assert denied["network"] == "ok" and denied["communication"] == "error"
    missing = run("Magewell", lambda req: httpx.Response(200, json={"status": 0}))
    assert missing["communication"] == "unknown" and missing["signal"] == "unknown"


@pytest.mark.parametrize(
    "status",
    [
        dict(Videoresolution="0x0", VideoFramerate="0p", AverageBitrate="0"),
        dict(
            VideoResolution="1920x1080",
            VideoFPS="59.94",
            ConnectionStatus="Disconnected",
            SourceName="A",
        ),
    ],
)
def test_play_variants(status):
    def route(request):
        assert request.url.port == 8080
        data = {
            b"/about": {"HostName": "PLAY", "FirmwareVersion": "F"},
            b"/decodestatus?ChNum=1": status,
            b"/connectTo": {"sourceName": "A"},
        }
        return httpx.Response(200, json=data[request.url.raw_path])

    result = run("BirdDog", route)
    assert result["signal"] == "error"
    assert result["metrics"]["source"] == "A" and result["metrics"]["firmware"] == "F"


def test_play_companion():
    variables = {
        "decode_source": "NDI 1",
        "source_status": "Connected",
        "video_resolution": "1280x720",
        "video_framerate": "25p",
    }

    def route(request):
        assert request.url.port == 8000
        if request.url.path == "/api/connections":
            return httpx.Response(
                200, json=[dict(label="play", status={"category": "good"})]
            )
        assert request.url.path.startswith("/api/variable/play/")
        key = request.url.path.split("/")[-2]
        return (
            httpx.Response(200, text=variables[key])
            if key in variables
            else httpx.Response(404)
        )

    result = run("BirdDog", route, decoderVia="companion")
    assert result["metrics"]["source"] == "NDI 1"
    assert result["metrics"]["fps"] == 25
    assert result["network"] == result["signal"] == "unknown"


def test_sender_progress_and_reset():
    video.history.cache_clear()
    runtime = dict(
        frames=11,
        running=True,
        error="",
        sources=["A"],
        inputStatus=[
            dict(age=2.1, source="A", connected=True, width=120, height=80),
            dict(age=98, source="B", connected=True, width=120, height=80),
        ],
    )
    data = dict(protocolVersion=1, instanceID="one", runtime=runtime)

    def sample(now):
        return video.multiview(data, dict(id=8, production=2), now)

    first = sample(0)
    assert first["signal"] == "unknown"
    assert first["metrics"]["inputs"] == [dict(source="A", age=2.1)]
    runtime["frames"] = 18
    assert sample(3)["signal"] == "ok"
    assert sample(9)["signal"] == "error"
    data["instanceID"] = "two"
    assert sample(10)["signal"] == "unknown"
    runtime["frames"] = 0
    assert sample(11)["signal"] == "unknown"
    runtime["running"] = False
    assert sample(14)["signal"] == "error"
    data["protocolVersion"] = 2
    assert sample(18)["communication"] == "unknown"


def test_sender_only_by_explicit_consent(monkeypatch):
    visits = []

    def route(request):
        assert str(request.url) == "http://127.0.0.1:53014/api/v1/status"
        assert request.headers.get("Authorization") == "Bearer synthetic"
        visits.append(True)
        return httpx.Response(
            200,
            json=dict(
                protocolVersion=1,
                instanceID="test",
                runtime=dict(
                    frames=2, running=True, error="synthetic", other="synthetic"
                ),
            ),
        )

    monkeypatch.delenv("STAGEWATCH_MULTIVIEW_TOKEN", raising=False)
    assert run("NDI-Multiview", route, ndiExport="1")["communication"] == "unknown"
    monkeypatch.setenv("STAGEWATCH_MULTIVIEW_TOKEN", "synthetic")
    assert run("NDI-Multiview", route)["communication"] == "unknown"
    result = run("NDI-Multiview", route, ndiExport="1")
    assert "synthetic" not in repr(result)
    assert result["operation"] == "error" and len(visits) == 1


def test_optional_sender_metadata(monkeypatch):
    video.history.cache_clear()
    monkeypatch.setattr(video.time, "time", lambda: 100)
    runtime = dict(
        frames=12,
        running=True,
        sampledAt=99,
        lastFrameAt=98,
        senderSource="MAIN",
        targetFps=25,
    )

    def read():
        return video.multiview(
            dict(protocolVersion=1, instanceID="native", runtime=runtime),
            dict(production=1, id=4),
            100,
        )

    assert read()["metrics"]["frameAge"] == 1
    assert read()["metrics"]["senderSource"] == "MAIN"
    runtime["lastFrameAt"] = 80
    assert read()["signal"] == "error"
    runtime["sampledAt"] = 60
    assert read()["communication"] == "unknown"
    runtime["sampledAt"] = 108
    assert "inputs" not in read()["metrics"]


@pytest.mark.parametrize("brand", ["BirdDog", "Magewell"])
def test_direct_decoder_health(brand):
    from backend.telemetry import sample, summarize
    d = dict(checks=[brand,"Ping"], options={"decoderVia":"api"}, maintenance=False, kind="Netzwerkgerät")
    def health(ping, api):
        return summarize(d, {"Ping":sample(ping),brand:api}, api["stamp"])
    up = sample("ok","ok")
    down = sample("unknown","error")
    assert health("error", up)["network"] == "ok"
    assert health("error", up)["status"] != "error"
    assert health("error", up)["signal"] == "unknown"
    assert health("ok", down)["status"] == "warning"
    assert health("error", down)["status"] == "error"
    assert health("error", sample("ok","error"))["status"] == "warning"
    assert health("ok", sample("ok","ok","error"))["status"] == "warning"
    d["options"]["ndiSource"] = "FOH"
    assert health("ok", up)["status"] == "warning"
    d["maintenance"] = True
    assert health("error", down)["status"] == "maintenance"


def test_live_routes_follow_receiver_without_changing_plan():
    def source(i, name, prod=2):
        return dict(id=i, name=f"QLab {i}", kind="Netzwerkstream", production=prod,
                    options={"ndiName": name}, checks=["NDI-Quelle"], maintenance=False, stale=False)

    a, b = source(1, "MAC.LOCAL (NDI Beamer)"), source(2, "MAC.LOCAL (NDI TV)")
    receiver = dict(id=3, kind="Netzwerkgerät", production=2, source=1,
                    options={"decoderVia":"api"}, checks=["Magewell","Ping"],
                    stale=False, maintenance=False, results={})
    items = [a, b, receiver, source(4, "MAC.LOCAL (NDI TV)", 7)]

    def route(name, connected=None, now=101, **extra):
        result = video.assess(dict(source=name, connected=connected, **extra), {}, "ok")
        result["stamp"] = 100
        receiver["results"]["Magewell"] = result
        video.live_routes(items, {2}, now)
        assert receiver["source"] == 1
        return receiver.get("ndiRoute")

    assert route("mac.local (ndi beamer)")["state"] == "Ausgewählt"
    assert route("NDI TV", True)["id"] == 2
    assert route("NDI TV", False)["state"] == "Kein Signal"
    assert route("NDI TV", True, width=1920, height=1080, rate=25, videoKbps=2000)["state"] == "Videodaten"
    assert route("NDI TV", True, now=131) is None
    assert route(None) is None
    assert route("UNKNOWNHOST (NDI TV)")["id"] is None
    items.append(source(5, "OTHER (NDI TV)"))
    assert route("NDI TV")["ambiguous"]
    assert route("NDI TV")["id"] is None
    assert route("MAC.LOCAL (NDI TV)")["id"] == 2
    receiver["maintenance"] = True
    assert route("NDI TV") is None


def test_birddog_live_route_uses_only_status_gets():
    def handle(req):
        if req.url.path == "/about":
            return httpx.Response(200, json={"HostName":"PLAY"})
        assert req.url.raw_path == b"/decodestatus?ChNum=1"
        return httpx.Response(200, json=dict(SourceName="Cam", ConnectionStatus="Connected",
             VideoResolution="1920x1080", VideoFPS="25", StreamBandwidth="12 Mbps"))
    result = run("BirdDog", handle)
    assert result["signal"] == "ok"
    device = dict(id=1, production=1, kind="Netzwerkgerät", checks=["BirdDog"],
                  stale=False, maintenance=False, results={"BirdDog": result})
    video.live_routes([device], {1}, result["stamp"])
    assert device["ndiRoute"]["name"] == "Cam"
    assert device["ndiRoute"]["state"] == "Videodaten"
    result["communication"] = "error"
    video.live_routes([device], {1}, result["stamp"])
    assert "ndiRoute" not in device


@pytest.mark.parametrize("state,rate,bandwidth,signal", [
    ("Connected", "30.00", "1Mbps", "ok"),
    ("Connected", "25.00", "1Mbps", "ok"),
    ("Connected", "25.00", "0Mbps", "unknown"),
    ("Disconnected", "25.00", "1Mbps", "error"),
    ("unknown", "30.00", "1Mbps", "unknown"),
])
def test_play_short_status_fields(state, rate, bandwidth, signal):
    def handle(req):
        assert req.method == "GET"
        if req.url.path == "/about":
            return httpx.Response(200, json={"HostName": "PLAY"})
        if req.url.path == "/connectTo":
            return httpx.Response(200, json={"sourceName": "Test (Cam)"})
        assert req.url.raw_path == b"/decodestatus?ChNum=1"
        return httpx.Response(200, json=dict(dashboard_vid_input="DEC1", cp2=state,
            vid_res="1920x1080", vid_fr=rate, avbr=bandwidth))

    result = run("BirdDog", handle)
    assert result["metrics"]["source"] == "Test (Cam)"
    assert result["metrics"]["resolution"] == "1920x1080"
    assert result["metrics"]["fps"] == float(rate)
    assert result["signal"] == signal
    assert result["operation"] == signal
    assert "output" not in result["metrics"]
    from backend.telemetry import sample, summarize
    device = dict(checks=["BirdDog", "Ping"], maintenance=False, kind="Decoder")
    checks = {"BirdDog": result, "Ping": sample("ok")}
    health = summarize(device, checks, result["stamp"])
    assert health["status"] == ("warning" if signal == "error" else signal)
    if signal == "ok":
        assert run("BirdDog", handle, ndiSource="Other")["operation"] == "error"
        assert run("BirdDog", handle, ndiSize="1280x720")["operation"] == "warning"
        assert summarize(device, checks, result["stamp"] + 600)["status"] == "stale"


@pytest.mark.parametrize("output, expected", [
    ("connected", "ok"), ("active", "ok"), ("unconnected", "warning"),
    (None, "unknown"), ("unsupported", "unknown"),
])
def test_magewell_output_health(output, expected):
    from backend.telemetry import sample, summarize

    ndi = dict(name="Beamer", connected=True)
    ndi.update({"video-width": 1920, "video-height": 1080,
                "video-field-rate": 30, "video-bit-rate": 95000})
    def route(request):
        return httpx.Response(200, json={"status": 0, "ndi": ndi,
                                         "device": {"output-state": output}})
    device = dict(checks=["Magewell", "Ping"], maintenance=False, kind="Decoder")
    def check():
        api = run("Magewell", route)
        checks = {"Magewell": api, "Ping": sample("ok")}
        return summarize(device, checks, api["stamp"])
    health = check()
    assert health["operation"] == health["status"] == expected
    ndi["video-bit-rate"] = 0
    assert check()["status"] != "ok"
    ndi["connected"] = False
    assert check()["status"] == "warning"


def test_birddog_partial_status():
    import asyncio
    import httpx
    from backend.telemetry import Round

    async def check():
        async def read(url):
            if url.endswith("/about"):
                return httpx.Response(200, json={"HostName": "Test"})
            raise TimeoutError()
        batch = Round(None)
        batch.read = read
        return await batch.run("BirdDog", {"host": "127.0.0.1"}, {})

    r = asyncio.run(check())
    assert r["communication"] == "ok"
    assert r["signal"] == "unknown"
