"""Read-only decoder telemetry. No NDI receiver, token discovery or control paths."""

import asyncio
import math
import os
import re
import time
from functools import lru_cache
from . import ndi, magewell as magewell_auth

import httpx

CHECKS = [ndi.CHECK, "Magewell", "BirdDog", "NDI-Multiview"]
MAGEWELL = {
    "device": {
        "name": "deviceName",
        "model": "deviceModel",
        "firmware": "deviceFwVersion",
        "temperature": "deviceCoreTemp",
        "uptime": "deviceUpTime",
        "output": "deviceOutputState",
    },
    "ethernet": {"rxKbps": "ethernetRxSpeedKbps"},
    "ndi": {
        "source": "sourceName",
        "connected": "sourceConnected",
        "width": "sourceVideoWidth",
        "height": "sourceVideoHeight",
        "rate": "sourceVideoFieldrate",
        "scan": "sourceVideoScan",
        "videoKbps": "sourceVideoBitrate",
        "dropped": "sourceVideoDropFrames",
    },
}
BIRDDOG = {
    "name": "device_name",
    "source": "decode_source",
    "connected": "source_status",
    "resolution": "video_resolution",
    "rate": "video_framerate",
}


def string(x):
    if isinstance(x, str) and x.strip().casefold() not in (
        "",
        "unknown",
        "undefined",
        "null",
    ):
        return x.strip()[:160]


def number(x):
    if isinstance(x, bool):
        return None
    try:
        n = float(x)
    except (ValueError, TypeError, OverflowError):
        return None
    if math.isfinite(n) and abs(n) <= 10**12:
        return int(n) if n.is_integer() else n


def connection(x):
    if isinstance(x, bool):
        return x
    return {"true": True, "false": False, "connected": True, "disconnected": False}.get(
        str(x).strip().lower()
    )


def magewell(data):
    device, eth, ndi = [
        data.get(k) if isinstance(data.get(k), dict) else {} for k in MAGEWELL
    ]
    return {
        "name": device.get("name"),
        "model": device.get("model"),
        "firmware": device.get("fw-version"),
        "temperature": device.get("core-temp"),
        "uptime": device.get("up-time"),
        "output": device.get("output-state"),
        "rxKbps": eth.get("rx-speed-kbps"),
        "source": ndi.get("name"),
        "connected": ndi.get("connected"),
        "width": ndi.get("video-width"),
        "height": ndi.get("video-height"),
        "rate": ndi.get("video-field-rate"),
        "scan": ndi.get("video-scan"),
        "videoKbps": ndi.get("video-bit-rate"),
        "dropped": ndi.get("video-drop-frames"),
    }


def birddog(about, status):
    # The PLAY support matrix and the example use different spellings.
    info = {k.lower(): v for k, v in status.items()}
    return {
        "name": about.get("HostName"),
        "firmware": about.get("FirmwareVersion"),
        "model": about.get("Model"),
        "source": info.get("sourcename"),
        "connected": info.get("connectionstatus", info.get("cp2")),
        "resolution": info.get("videoresolution", info.get("vid_res")),
        "rate": info.get("videofps", info.get("videoframerate", info.get("vid_fr"))),
        "bandwidth": info.get("streambandwidth", info.get("averagebitrate", info.get("avbr"))),
    }


async def direct(name, d, batch):
    from .telemetry import sample

    host = d["host"]
    if name == "Magewell":
        data = await magewell_auth.summary(d, batch)
        status = data.get("status")
        if type(status) is not int or status != 0:
            return sample(
                "ok",
                "error" if type(status) is int else "unknown",
                Hinweis=(
                    "Geräte-API erfordert Anmeldung"
                    if status == 37
                    else "Anmeldung abgelehnt · Zugangsdaten prüfen"
                    if status == 36
                    else "API-Status ungültig"
                ),
                code=status if type(status) is int else None,
            )
        raw = magewell(data)
    else:
        base = f"http://{host}:8080"
        about = (await batch.read(base + "/about")).json()
        if not string(about.get("HostName")):
            return sample("ok", "unknown", Hinweis="BirdDog-Gerätedaten fehlen")
        try:
            status = (await batch.read(base + "/decodestatus?ChNum=1")).json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code not in (404, 405):
                raise
            status = {}
        except (httpx.HTTPError, asyncio.TimeoutError):
            return sample("ok", "error", Hinweis="BirdDog-Decoderstatus nicht erreichbar")
        raw = birddog(about, status)
        if not raw.get("source"):
            # Read current selection only. No selection arguments, no PUT/POST.
            try:
                selection = (await batch.read(base + "/connectTo")).json()
                raw["source"] = selection.get("sourceName") or selection.get(
                    "SourceName"
                )
            except (httpx.HTTPError, asyncio.TimeoutError, ValueError, AttributeError):
                pass
    result = assess(raw, d.get("options", {}), "ok", direct_adapter=name)
    if d.get("options", {}).get("ndiSource", "").strip() and not result["metrics"].get("source"):
        result["metrics"]["Hinweis"] = "Erwartete NDI-Quelle nicht bestätigt"
    return result


def assess(raw, options, net, *, direct_adapter=None):
    from .telemetry import sample

    m = {
        k: string(raw.get(k))
        for k in ("name", "firmware", "model", "source", "scan", "output")
    }
    for k in ("uptime", "temperature", "rxKbps", "videoKbps", "dropped"):
        m[k] = number(raw.get(k))
    bandwidth = raw.get("bandwidth")
    m["bandwidth"] = string(bandwidth) or number(bandwidth)
    m["connected"] = connection(raw.get("connected"))
    m = {k: v for k, v in m.items() if v is not None}
    width, height = number(raw.get("width")), number(raw.get("height"))
    size = re.fullmatch(
        r"(\d{1,5})\s*[x×]\s*(\d{1,5})", str(raw.get("resolution")), re.I
    )
    if size:
        width, height = map(int, size.groups())
    if type(width) is int and type(height) is int and width >= 0 and height >= 0:
        m["resolution"] = f"{width}x{height}"
    rate = re.fullmatch(
        r"(\d{1,3}(?:\.\d+)?)\s*(i|p|fps)?", str(raw.get("rate")).strip().lower()
    )
    if rate:
        if rate[2] == "i" or "interlac" in str(m.get("scan")).lower():
            m["fieldRate"] = float(rate[1])
        else:
            m["fps"] = float(rate[1])
    errors, warnings = [], []
    signal = "unknown"
    if m.get("connected") is False:
        errors.append("Quelle getrennt oder Empfang deaktiviert")
        signal = "error"
    if 0 in (width, height, m.get("fps"), m.get("fieldRate")):
        errors.append("Kein gültiges Eingangsformat")
        signal = "error"
    bandwidth_value = re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)\s*(?:[kmg]?b(?:it)?(?:/s|ps))?",
                                   str(m.get("bandwidth", "")).strip(), re.I)
    positive_rate = bandwidth_value and float(bandwidth_value[1].replace(",", ".")) > 0
    if (
        signal == "unknown"
        and "resolution" in m
        and (m.get("fps") or m.get("fieldRate"))
        and (m.get("videoKbps", 0) > 0 or (positive_rate and m.get("connected") is True))
    ):
        # Video data and format detected. No proof of individual decoded frames.
        signal = "ok"
    expected = options.get("ndiSource", "").strip()
    if expected and m.get("source") and expected.casefold() != m["source"].casefold():
        errors.append("Falsche NDI-Quelle")
    if (
        options.get("ndiSize")
        and m.get("resolution")
        and options["ndiSize"].lower() != m["resolution"]
    ):
        warnings.append("Auflösung abweichend")
    expected_fps = number(options.get("ndiFps"))
    if expected_fps and m.get("fps") and abs(expected_fps - m["fps"]) > 0.02:
        warnings.append("Bildrate abweichend")
    if m.get("output") == "unconnected":
        warnings.append("Ausgang ohne Verbindung")
    if m.get("dropped", 0) > 0:
        warnings.append("Verworfene Videoframes")
    comm = "ok" if m else "unknown"
    if not any(k in m for k in ("source", "resolution", "connected", "videoKbps")):
        m["Hinweis"] = "Decoderdiagnose fehlt"
    if errors or warnings:
        m["Meldungen"] = errors + warnings
    operation = "unknown"
    if errors:
        operation = "error"
    elif warnings:
        operation = "warning"
    elif (
        signal == "ok"
        and m.get("connected") is True
        and m.get("source")
        and (
            direct_adapter == "BirdDog"
            or (direct_adapter == "Magewell" and m.get("output") in ("connected", "active"))
        )
    ):
        operation = "ok"
    result = sample(net, comm, operation, **m)
    result["signal"] = signal
    return result


@lru_cache(maxsize=256)
def history(key):
    return {}


def multiview(data, d, now):
    from .telemetry import sample

    runtime = data.get("runtime")
    if (
        data.get("protocolVersion") != 1
        or not string(data.get("instanceID"))
        or not isinstance(runtime, dict)
    ):
        return sample(comm="unknown", Hinweis="Multiview-Status inkompatibel")
    frames, running = runtime.get("frames"), runtime.get("running")
    if (
        type(frames) is not int
        or not 0 <= frames <= 2**63 - 1
        or type(running) is not bool
    ):
        return sample(comm="unknown", Hinweis="Senderzähler fehlt")
    # Optional extension for a dedicated metadata-only monitoring grant.
    # The native v1 status endpoint also works without these fields.
    m = {"sending": running, "frames": frames}
    sampled = number(runtime.get("sampledAt"))
    last_frame = number(runtime.get("lastFrameAt"))
    if "sampledAt" in runtime and (
        sampled is None or not 0 <= time.time() - sampled <= 5
    ):
        return sample(Hinweis="Multiview-Messung veraltet oder ungültig")
    if string(runtime.get("senderSource")):
        m["senderSource"] = string(runtime["senderSource"])
    if 0 < (number(runtime.get("targetFps")) or 0) <= 240:
        m["targetFps"] = number(runtime["targetFps"])
    if sampled is not None and last_frame is not None and 0 < last_frame <= sampled:
        m["frameAge"] = round(sampled - last_frame, 2)
    sources = runtime.get("sources")
    if isinstance(sources, list):
        m["visible"] = [string(x) for x in sources[:128] if string(x)]
    inputs = runtime.get("inputStatus")
    if isinstance(inputs, list):
        m["inputs"] = [
            dict(source=string(x["source"]), age=number(x["age"]))
            for x in inputs[:128]
            if isinstance(x, dict)
            and string(x.get("source"))
            and x.get("connected") is True
            and number(x.get("age")) is not None
            and 0 <= number(x["age"]) < 3
            and (number(x.get("width")) or 0) > 0
            and (number(x.get("height")) or 0) > 0
        ]
    state = history((d["production"], d["id"], data["instanceID"]))
    signal = "unknown"
    if not running:
        state.clear()
        signal = "error"
        m["Meldungen"] = ["Multiview-Sender inaktiv"]
    else:
        if not state or frames < state["frames"] or not 0 <= now - state["last"] <= 30:
            state.update(changed=now)
        elif frames > state["frames"]:
            state.update(changed=now)
            signal = "ok"
        elif now - state["changed"] >= 5:
            signal = "error"
            m["Meldungen"] = ["Senderzähler steht"]
        state.update(last=now, frames=frames)
    op = "unknown"
    if runtime.get("ndiAvailable") is False or string(runtime.get("error")):
        op = "error"
        m.setdefault("Meldungen", []).append("Multiview meldet einen Fehler")
    if running and m.get("frameAge", 0) >= 5:
        signal = "error"
        m.setdefault("Meldungen", []).append("Letzter Sendeframe veraltet")
    result = sample(comm="ok", op=op, **m)
    result["signal"] = signal
    return result


async def probe(name, d, c, batch):
    from .telemetry import sample

    opts = d.get("options", {})
    if name == ndi.CHECK:
        return await ndi.observe(batch, opts.get("ndiName"))
    if name == "NDI-Multiview":
        token = os.getenv("STAGEWATCH_MULTIVIEW_TOKEN")
        if not token or opts.get("ndiExport") != "1":
            return sample(Hinweis="Lokale Multiview-Freigabe fehlt")
        data = (await batch.read("http://127.0.0.1:53014/api/v1/status", token)).json()
        return multiview(data, d, time.monotonic())
    if opts.get("decoderVia") == "companion":
        mapping = (
            BIRDDOG
            if name == "BirdDog"
            else {k: v for group in MAGEWELL.values() for k, v in group.items()}
        )
        result = await batch.companion("Modul", dict(d, variables=mapping), c)
        if result["communication"] != "ok":
            return sample(
                comm=result["communication"], Hinweis="Companion-Verbindung prüfen"
            )
        return assess(result["metrics"], opts, "unknown")
    try:
        return await direct(name, d, batch)
    except httpx.HTTPStatusError as exc:
        return sample(
            "ok",
            "error",
            Hinweis=f"HTTP {exc.response.status_code} · Decoder-API prüfen",
        )
    except (ValueError, TypeError, KeyError, AttributeError):
        return sample("ok", "error", Hinweis="Ungültige Decoder-Antwort")
    except (httpx.HTTPError, asyncio.TimeoutError):
        return sample(comm="error", Hinweis="Decoder-API nicht erreichbar")


def live_routes(items, active, now):
    """Derive current paths per snapshot without writing expectations or polling media."""
    from .telemetry import TTL

    sources = {}
    for d in items:
        d.pop("ndiRoute", None)
        if d["production"] not in active or d["kind"] != "Netzwerkstream":
            continue
        name = d.get("options", {}).get("ndiName", "").strip()
        if name:
            sources.setdefault(d["production"], []).append((name.casefold(), d))

    for d in items:
        if (d["production"] not in active or d["maintenance"] or d["stale"]
                or d.get("options", {}).get("decoderVia") == "companion"):
            continue
        checks = set(d["checks"]) & {"BirdDog", "Magewell"}
        if len(checks) != 1:
            continue
        result = d["results"].get(checks.pop())
        if (not result or result["communication"] != "ok"
                or not 0 <= now - result["stamp"] <= TTL):
            continue
        m = result["metrics"]
        selected = string(m.get("source"))
        if not selected:
            continue
        key = selected.casefold()
        pool = sources.get(d["production"], [])
        hits = [s for full, s in pool if full == key]
        if not hits and " (" not in key:
            hits = [s for full, s in pool if full.endswith(f" ({key})")]
        source = hits[0] if len(hits) == 1 else None
        if result["signal"] == "error" or m.get("connected") is False:
            state = "Kein Signal"
        elif result["signal"] == "ok":
            state = "Videodaten"
        elif m.get("connected") is True:
            state = "Verbunden"
        else:
            state = "Ausgewählt"
        d["ndiRoute"] = dict(
            id=source["id"] if source else None,
            name=source["name"] if source else selected,
            state=state,
            ambiguous=len(hits) > 1,
        )
