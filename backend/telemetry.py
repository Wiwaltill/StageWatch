"""One bounded read-only polling round. Never contact camera or TV addresses."""

import asyncio
import os
import time
from datetime import datetime
from urllib.parse import quote

import httpx
from .adapters import check
from . import local_apps, surfaces, snmp_access
from .inventory import parents
from .extensions import ADAPTERS

TTL = 30
VARIABLES = {
    "Sony": "connected connection_status camera_name recording recording_status recording_time recording_time_seconds remaining_time_seconds remaining_slot recording_available recording_pending battery external_power power_source temperature_status temperature_warning overheating active_card_slot last_update last_error".split(),
    "Hisense": "connection power source_id source_name volume mute".split(),
}


def enabled(name, d, c):
    if name == "Mac-Prozess":
        return (
            local_apps.canonical(d.get("name", "")) is not None
            and d["kind"] == "Lokale Anwendung"
        )
    if name == "NDI-Quelle":
        return bool(d.get("options", {}).get("ndiName"))
    if name in ADAPTERS:
        opts = d.get("options", {})
        if name in ("Magewell", "BirdDog") and opts.get("decoderVia") == "companion":
            return bool(c["companion"] and c["companion_port"] and d["instance"])
        if name == "MIDI-Timecode":
            return bool(opts.get("midi_uid"))
        if name == "NDI-Multiview":
            return opts.get("ndiExport") == "1"
        if name == "M4250":
            return bool(d["host"] and (opts.get("ifIndices") or snmp_access.credentials(d)))
        if name == "grandMA3 OSC" and not opts.get("ma_port"):
            return False
        if name in ("ArtTimeCode", "grandMA3 OSC", "Agent · grandMA3", "Agent · DMX-Key"):
            return bool(d["host"] and opts.get("listen_ip"))
        return bool(d["host"])
    if name == "Demo":
        return True
    if name in ("Ping", "TCP"):
        return bool(d["host"])
    if name in ("Show-Timer", "Timer-Client"):
        return bool(c["timer_port"] and (name == "Show-Timer" or d["instance"]))
    return bool(
        c["companion"]
        and c["companion_port"]
        and (name == "Companion" or d["instance"])
    )


def sample(net="unknown", comm="unknown", op="unknown", **metrics):
    return dict(
        network=net,
        communication=comm,
        operation=op,
        signal="unknown",
        metrics=metrics,
        stamp=int(time.time()),
    )


def pathpart(value):
    if value in ("", ".", ".."):
        raise ValueError()
    return quote(value, safe="")


class Round:
    def __init__(self, client):
        self.client = client
        self.cache = {}
        self.limit = asyncio.Semaphore(4)

    async def fetch(self, url, token):
        async with self.limit:
            headers = {"Authorization": "Bearer " + token} if token else {}
            response = await asyncio.wait_for(self.client.get(url, headers=headers), 3)
            response.raise_for_status()
            return response

    async def read(self, url, token=""):
        if url not in self.cache:
            self.cache[url] = asyncio.create_task(self.fetch(url, token))
        return await self.cache[url]

    async def run(self, name, d, c):
        try:
            if name == "Mac-Prozess":
                if not enabled(name, d, c):
                    return sample(Hinweis="Keine eindeutige lokale Anwendung")
                if "mac_apps" not in self.cache:
                    self.cache["mac_apps"] = asyncio.create_task(
                        asyncio.to_thread(local_apps.detect)
                    )
                apps = await self.cache["mac_apps"]
                app = apps.get(local_apps.canonical(d["name"]))
                if not app:
                    return sample(Hinweis="Anwendung nicht erkannt")
                if local_apps.canonical(d["name"]) == local_apps.schorsch.NAME:
                    if not app["running"]:
                        return sample(op="warning", Prozess="nicht gestartet",
                                      Messung="App beendet", messprotokoll=False)
                    values = await asyncio.to_thread(local_apps.schorsch.recording)
                    return sample(Prozess="läuft", **values)
                return sample(
                    op="unknown" if app["running"] else "warning",
                    Prozess="läuft" if app["running"] else "nicht gestartet",
                    Hinweis="Prozessprüfung ohne Betriebsnachweis",
                )
            if name in ADAPTERS:
                return await ADAPTERS[name].probe(name, d, c, self)
            if name in ("Ping", "TCP", "Demo"):
                async with self.limit:
                    r = await check(dict(d, adapter=name))
                return sample(*r)
            if name in ("Show-Timer", "Timer-Client"):
                data = (
                    await self.read(f"http://127.0.0.1:{c['timer_port']}/api/state")
                ).json()
                fields = "id code name platform online requestIntervalMs legacy needsReload".split()
                rows = data.get("devices")
                if not isinstance(rows, list):
                    return sample(comm="ok", Hinweis="Displayliste fehlt")
                clients = []
                for row in rows:
                    if not isinstance(row, dict) or not row.get("id"):
                        continue
                    entry = {k: row[k] for k in fields if k in row}
                    if type(entry.get("online")) is not bool:
                        entry.pop("online", None)
                    clients.append(entry)
                if name == "Show-Timer":
                    return sample(
                        "ok",
                        "ok",
                        "ok",
                        clients=clients,
                        waitSeconds=data.get("waitSeconds"),
                    )
                client = next(
                    (x for x in clients if d["instance"] == str(x["id"])), None
                )
                if not client and len(rows) != len(clients):
                    return sample(Hinweis="Displayliste unvollständig")
                if not client:
                    return sample("unknown", "error", online=False, Hinweis="Display nicht mehr gemeldet")
                online = client.get("online")
                op = (
                    "warning"
                    if client.get("legacy") or client.get("needsReload")
                    else "unknown"
                )
                return sample(
                    "unknown",
                    (
                        "ok"
                        if online is True
                        else "error" if online is False else "unknown"
                    ),
                    op,
                    **client,
                )
            if name in ("Companion", "Sony", "Hisense", "Modul", "Oberfläche"):
                return await self.companion(name, d, c)
            raise ValueError("Unbekannte Prüfung")
        except (
            httpx.HTTPError,
            asyncio.TimeoutError,
            KeyError,
            ValueError,
            TypeError,
            AttributeError,
        ) as exc:
            detail = (
                f"HTTP {exc.response.status_code}"
                if isinstance(exc, httpx.HTTPStatusError)
                else "Abruf fehlgeschlagen"
            )
            return sample("unknown", "error", Hinweis=detail)

    async def companion(self, name, d, c):
        base = f"http://{c['companion']}:{c['companion_port']}"
        label = d["instance"]
        if name == "Oberfläche":
            # Never forward a bearer credential to a browser-selected host.
            token = surfaces.credential(base)
            if not token:
                return sample(Hinweis="Token oder Serverfreigabe fehlt")
            surface = (
                await self.read(base + "/api/v2/surfaces/v1/" + pathpart(label), token)
            ).json().get("data")
            connected = surface.get("isConnected") if isinstance(surface, dict) else None
            return sample(
                "unknown",
                (
                    "ok"
                    if connected is True
                    else "error" if connected is False else "unknown"
                ),
                isConnected=connected,
            )
        deadline = asyncio.get_running_loop().time() + 8
        modules = (await self.read(base + "/api/connections")).json()
        if not isinstance(modules, list):
            raise ValueError()
        modules = [x for x in modules if isinstance(x, dict) and isinstance(x.get("label"), str) and x["label"]]
        if name == "Companion":
            return sample("ok", "ok", "ok", Module=[x["label"] for x in modules])
        module = next((x for x in modules if x["label"] == label), None)
        if not module:
            return sample("unknown", "unknown", Hinweis="Instanz fehlt")
        if module.get("enabled") is False:
            return sample(comm="warning", Hinweis="Modul in Companion deaktiviert")
        status = module.get("status")
        if not isinstance(status, dict):
            status = {}
        category = status.get("category")
        comm = (
            "ok"
            if category in ("ok", "good")
            else (
                "error"
                if category == "error"
                or status.get("level") == "error"
                else (
                    "warning"
                    if category == "warning" or status.get("level") == "warning"
                    else "unknown"
                )
            )
        )
        values = {"Modulstatus": category}
        missing = []
        keys = dict.fromkeys(VARIABLES.get(name, []) + list(d["variables"]))
        if name == "Sony":
            keys = dict.fromkeys(["connected", "last_update", "overheating", *keys])
        for key in keys:
            if asyncio.get_running_loop().time() >= deadline:
                missing.append(key)
                continue
            variable = d["variables"].get(key, key)
            try:
                response = await self.read(
                    base
                    + "/api/variable/"
                    + pathpart(label)
                    + "/"
                    + pathpart(variable)
                    + "/value"
                )
                values[key] = response.text[:256]
            except (httpx.HTTPError, asyncio.TimeoutError):
                missing.append(key)
        if missing:
            values["Fehlend"] = missing
        op = "unknown"
        if name == "Sony":
            if values.get("connected") not in ("true", "false") and comm == "ok":
                comm = "unknown"
            if values.get("connected") == "false":
                comm = "error"
            if values.get("overheating") == "true":
                op = "error"
            elif values.get("temperature_warning") == "true":
                op = "warning"
            elif (
                values.get("connected") == "true"
                and values.get("temperature_status") == "normal"
                and values.get("recording_available") == "true"
            ):
                op = "ok"
            values["Zeitbasis"] = "Schätzung"
            result = sample("unknown", comm, op)
            result["metrics"] = values
            try:
                date = datetime.fromisoformat(
                    values["last_update"].replace("Z", "+00:00")
                )
                if not date.tzinfo:
                    raise ValueError()
                result["stamp"] = int(date.timestamp())
            except (KeyError, ValueError, OverflowError, OSError):
                result["stamp"] = 0
            # A current disconnect is independent of the last camera sample.
            if comm == "error":
                result["operation"] = "unknown"
                result["stamp"] = int(time.time())
            return result
        if name == "Hisense":
            if values.get("connection") == "disconnected":
                comm = "error"
            elif values.get("connection") != "connected" and comm == "ok":
                comm = "unknown"
            if values.get("power") == "on" and comm == "ok":
                source = [
                    values.get(k, "").strip().casefold()
                    for k in ("source_id", "source_name")
                ]
                if d["expected"] and not any(source):
                    op = "unknown"
                elif d["expected"] and d["expected"].casefold() not in source:
                    op = "warning"
                else:
                    op = "ok"
            elif values.get("power") == "off" and comm == "ok":
                op = "warning"
        result = sample("unknown", comm, op)
        result["metrics"] = values
        if name == "Modul" and comm == "ok":
            result["signal"] = {"true": "ok", "false": "error"}.get(
                values.get("signal"), "unknown"
            )
        return result


def summarize(d, checks, now):
    stale = any(not 0 <= now - x["stamp"] <= TTL for x in checks.values())

    def combine(key):
        values = [x[key] for x in checks.values() if 0 <= now - x["stamp"] <= TTL]
        return next((v for v in ("error", "warning", "ok") if v in values), "unknown")

    levels = {
        k: combine(k) for k in ("network", "communication", "operation", "signal")
    }
    status = "unknown"
    if d["maintenance"]:
        status = "maintenance"
    elif not checks:
        status = "unconfigured"
    elif "error" in levels.values():
        status = "error"
    elif stale:
        status = "stale"
    elif "warning" in levels.values():
        status = "warning"
    elif len(checks) < len(d["checks"]) or any(
        "Fehlend" in x["metrics"] or "Hinweis" in x["metrics"] for x in checks.values()
    ):
        status = "unknown"
    elif (
        levels["communication"] == levels["operation"] == "ok"
        and (
            levels["network"] == "ok"
            # Sony and Hisense report via Companion without direct network probes.
            or (d["checks"] in (["Sony"], ["Hisense"]) and checks.keys() == set(d["checks"]))
        )
    ) and (
        d["kind"] not in ("Netzwerkstream", "Timecode-Signal")
        or levels["signal"] == "ok"
    ):
        status = "ok"
    # A valid API reply proves reachability even if the decoder blocks ICMP.
    # Preserve the individual check results and never infer video from either.
    decoder = next((k for k in ("BirdDog", "Magewell") if k in checks), None)
    if (decoder and set(d["checks"]) == {decoder, "Ping"} and "Ping" in checks
            and d.get("options", {}).get("decoderVia") != "companion" and not d["maintenance"]):
        api = checks[decoder]
        if stale:
            status = "stale"
        elif api["network"] == "ok" or checks["Ping"]["network"] == "ok":
            levels["network"] = "ok"
            expected = d.get("options", {}).get("ndiSource", "").strip()
            if (api["communication"] != "ok" or api["operation"] in ("error", "warning")
                    or api["signal"] == "error" or (expected and not api["metrics"].get("source"))):
                status = "warning"
            elif (api["network"] == "ok"
                  and api["operation"] == api["signal"] == "ok"):
                status = "ok"
            else:
                status = "unknown"  # Online is a communication observation.
        elif checks["Ping"]["network"] == "error" and api["communication"] == "error":
            status = "error"
        else:
            status = "unknown"
    return dict(**levels, status=status, stale=stale)


def causes(items, configs):
    index = {d["id"]: d for d in items}
    for d in items:
        todo = list(parents(d))
        seen = set()
        problems = []
        while todo:
            key = todo.pop()
            if key in seen or key not in index:
                continue
            seen.add(key)
            parent = index[key]
            if parent["status"] in ("error", "stale", "maintenance", "warning"):
                problems.append(parent["name"])
            todo.extend(parents(parent))
        d["blocked"] = problems
        net = next(
            (
                n
                for n in configs[d["production"]]["networks"]
                if n["name"] == d["segment"]
            ),
            None,
        )
        anchor = index.get(net["anchor"]) if net else None
        d["outage"] = bool(anchor and anchor != d and anchor["network"] == "error")
        if (
            d["outage"]
            and d["status"] == "error"
            and d["network"] != "ok"
            and d["operation"] != "error"
        ):
            d["status"] = "unknown"
