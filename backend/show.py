"""Read-only QLab queries, passive ArtTimeCode, CoreMIDI and grandMA3 input."""

import asyncio
import errno
import ipaddress
import json
import os
import re
import socket
import time
from pathlib import Path

from . import osc, qlab_access, surfaces

CHECKS = ["QLab OSC", "ArtTimeCode", "MIDI-Timecode", "grandMA3 OSC"]
QLAB, ART, MTC, MA = CHECKS
RATES = (24, 25, 30000 / 1001, 30)
MAX_LISTENERS = 12


def reading(net="unknown", comm="unknown", op="unknown", signal="unknown", **metrics):
    return dict(
        network=net,
        communication=comm,
        operation=op,
        signal=signal,
        stamp=int(time.time()),
        metrics=metrics,
    )


def port(value):
    n = int(value)
    if not 1 <= n <= 65535:
        raise ValueError("Port")
    return n


def slip(data):
    return (
        b"\xc0"
        + data.replace(b"\xdb", b"\xdb\xdd").replace(b"\xc0", b"\xdb\xdc")
        + b"\xc0"
    )


def reply_matches(path, response, playhead_number=None):
    # QLab 5.6.6 keeps /playhead/ in the OSC envelope but resolves it
    # to the cue number or internal ID in the JSON address.
    actual = response.get("address")
    if actual == path:
        return True
    if not path.endswith(("/cue/playhead/number", "/cue/playhead/name")):
        return False
    workspace, field = path.split("/cue/playhead/")
    if isinstance(actual, str) and re.fullmatch(
        re.escape(workspace) + r"/cue_id/[a-zA-Z0-9_-]{1,80}/" + field, actual
    ):
        return True
    number = response.get("data") if path.endswith("/number") else playhead_number
    return (isinstance(number, str) and "/" not in number
            and actual == path.replace("/cue/playhead/", f"/cue/{number}/"))


async def ask(reader, writer, path, *, passcode=None, playhead_number=None, with_address=False):
    if passcode is None:
        packet = osc.message(path)
    else:
        if not re.fullmatch(r"/workspace/[a-zA-Z0-9_-]{1,80}/connect", path):
            raise ValueError("QLab-Anmeldung")
        packet = osc.string(path) + osc.string(",s") + osc.string(passcode)
    writer.write(slip(packet))
    await writer.drain()
    for _ in range(12):
        packet = (await reader.readuntil(b"\xc0"))[:-1]
        if not packet:
            continue
        address, args = osc.decode(
            packet.replace(b"\xdb\xdc", b"\xc0").replace(b"\xdb\xdd", b"\xdb")
        )
        if address != "/reply" + path or len(args) != 1 or not isinstance(args[0], str):
            continue
        response = json.loads(args[0])
        if not reply_matches(path, response, playhead_number):
            if path.endswith("/cue/playhead/name"):
                # The playhead may have moved between the two reads.
                return None
            continue
        if passcode is not None and response.get("status") == "badpass":
            return "badpass"
        if response.get("status") == "denied":
            raise PermissionError
        if response.get("status") != "ok":
            return None
        if with_address:
            return response.get("data"), response["address"].rsplit("/", 1)[0]
        return response.get("data")
    raise ValueError("Antwortzuordnung")


async def playhead(reader, writer, base):
    path = base + "/cue/playhead/"
    first = await ask(reader, writer, path + "number", with_address=True)
    if not first or not isinstance(first[0], str):
        return {}
    number, cue = first
    second = await ask(reader, writer, path + "name", playhead_number=number, with_address=True)
    # A moved playhead must never pair one cue's number with another cue's name.
    if not second or second[1] != cue or not isinstance(second[0], str):
        return {}
    return {"Nächste Cue": number[:128] or "Ohne Nummer", "Name am Playhead": second[0][:128]}


async def qlab(host, options, key=None):
    started = time.monotonic()
    if key:
        qlab_access.observed.pop(key, None)
    reader, writer = await asyncio.open_connection(
        host, port(options.get("qlab_port") or 53000), limit=262144
    )
    info = {}
    try:
        spaces = await ask(reader, writer, "/workspaces")
        if not isinstance(spaces, list):
            raise ValueError("Workspace-Liste")
        info["Workspaces"] = [str(x["displayName"])[:128] for x in spaces[:32]]
        expected = options.get("qlab_workspace", "").strip()
        matches = [
            x
            for x in spaces
            if not expected or expected in (x["uniqueID"], x["displayName"])
        ]
        if len(matches) != 1:
            return reading(
                "ok",
                "ok",
                "warning" if expected and not matches else "unknown",
                Hinweis="Workspace fehlt oder nicht eindeutig",
                **info,
            )
        target = matches[0]
        uid = target["uniqueID"]
        if not isinstance(uid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", uid):
            raise ValueError("Workspace-ID")
        info["Workspace"] = str(target["displayName"])[:128]
        base = "/workspace/" + uid
        if key:
            qlab_access.observed[key] = (uid, info["Workspace"], time.monotonic())
            saved = surfaces.credential(key)
            if saved.startswith("paused:"):
                return reading("ok", "warning", Hinweis="QLab-Anmeldung unbestätigt · Prüfung pausiert", **info)
            if saved in ("denied", "rejected"):
                return reading("ok", "warning", Hinweis="QLab-Passcode erneut eingeben", **info)
            if saved:
                bound, _, code = saved.partition(":")
                if bound != uid or not re.fullmatch("[0-9]{4}", code):
                    return reading("ok", "warning", Hinweis="Passcode gehört zu anderem Workspace", **info)
                try:
                    accepted = await ask(reader, writer, base + "/connect", passcode=code)
                except PermissionError:
                    accepted = "denied"
                # QLab also returns "ok:" with an optional connection suffix.
                # Only the subsequent read queries confirm access to cue data.
                if not (isinstance(accepted, str) and
                        (accepted == "ok" or accepted.startswith("ok:"))):
                    denied = accepted in ("badpass", "denied")
                    if surfaces.credential(key) == saved:
                        surfaces.save_credential(key, "denied" if denied else "paused:" + saved)
                    reason = ("QLab-Anmeldung abgelehnt · Passcode und View prüfen" if denied
                              else "QLab-Antwort unklar · Anmeldung pausiert")
                    return reading("ok", "warning", Hinweis=reason, **info)
        current = await ask(reader, writer, base + "/currentCueList")
        if isinstance(current, str):
            info["Aktive Cue-Liste"] = current[:128] or "Ohne Nummer"
        running = await ask(reader, writer, base + "/runningCues/shallow")
        if not isinstance(running, list):
            return reading("ok", "ok", Hinweis="Laufende Cues nicht lesbar", **info)
        info["Laufende Cues"] = [
            " · ".join(str(x[k]) for k in ("number", "name") if x.get(k))[:128]
            for x in running[:24]
        ]
        info["Anzahl laufender Cues"] = len(running)
        # Keep optional metadata inside the probe's two-second deadline.
        remaining = 1.8 - (time.monotonic() - started)
        if remaining > 0:
            try:
                info.update(await asyncio.wait_for(playhead(reader, writer, base), min(remaining, 0.6)))
            except PermissionError:
                info["Hinweis"] = "QLab verweigert Playhead-Lesezugriff"
            except (OSError, EOFError, ValueError, TypeError, AttributeError, asyncio.LimitOverrunError):
                info["Hinweis"] = "Playhead nicht lesbar"
        return reading("ok", "ok", **info)
    except PermissionError:
        return reading("ok", "warning", Hinweis="QLab verweigert Lesezugriff", **info)
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            # A reset during cleanup must not replace an already confirmed reading.
            pass


def art(data, stream):
    if (
        len(data) != 19
        or data[:10] != b"Art-Net\0\x00\x97"
        or int.from_bytes(data[10:12], "big") < 14
        or data[13] != stream
    ):
        return None
    frames, sec, minute, hour, rate = data[14:19]
    return (hour, minute, sec, frames, rate, 0)


def position(hour, minute, sec, frame, rate):
    if (
        not 0 <= rate < 4
        or not 0 <= hour < 24
        or not 0 <= minute < 60
        or not 0 <= sec < 60
        or not 0 <= frame < (24, 25, 30, 30)[rate]
    ):
        raise ValueError("Timecode")
    minutes = hour * 60 + minute
    count = (minutes * 60 + sec) * (24, 25, 30, 30)[rate] + frame
    if rate == 2:
        if minute % 10 and sec == 0 and frame < 2:
            raise ValueError("Drop-Frame")
        count -= 2 * (minutes - minutes // 10)
    return count


class Track:
    def __init__(self):
        self.last = None
        self.changed = None
        self.data = {}
        self.gaps = 0
        self.jump = None
        self.jumped = None
        self.still_since = None
        self.error = None

    def update(self, tc, now):
        h, m, s, f, rate, correction = tc
        count = position(h, m, s, f, rate) + correction
        delta = now - self.last if self.last is not None else None
        moved = None
        if delta is not None and delta > 0.5:
            self.gaps += 1
        if delta is not None and 0 <= delta <= 0.5 and self.data.get("rate") == rate:
            frames = count - self.data["frames"]
            if frames < 0 or frames - delta * RATES[rate] > 4:
                self.jump = "Rücksprung" if frames < 0 else "Sprung"
                self.jumped = now
                self.changed = None
                self.still_since = None
            elif frames > 0:
                moved = True
                self.changed = now
                self.still_since = None
            else:
                if self.still_since is None:
                    self.still_since = self.last
                if now - self.still_since >= 0.25:
                    moved = False
                elif self.changed is not None:
                    moved = True
        else:
            self.changed = None
            self.still_since = None
        self.last = now
        self.data = dict(
            timecode=f"{h:02}:{m:02}:{s:02}:{f:02}",
            frames=count,
            rate=rate,
            fps=round(RATES[rate], 4),
            drop=rate == 2,
            correction=correction,
            received=now,
            gaps=self.gaps,
            jump=self.jump,
            jumped=self.jumped,
        )
        if moved is not None:
            self.data["running"] = "true" if moved else "false"

    def snapshot(self, name, now):
        if self.error:
            return reading(Hinweis=self.error, lost=self.last is not None)
        if self.last is None:
            return reading(Hinweis="Noch kein gültiges Paket")
        data = self.data.copy()
        fresh = 0 <= now - self.last < (3 if name == MA else 1)
        if not fresh:
            data.pop("running", None)
            data["Hinweis"] = "Empfang unterbrochen"
            if name != MA:
                data["gaps"] += 1
                data["lost"] = True
            return reading(**data)
        if name == MA:
            return reading("ok", "ok", **data)
        if now - self.last > 0.25:
            data.pop("running", None)
        return reading("ok" if name == ART else "unknown", "ok", signal="ok", **data)


class Receiver:
    def __init__(self, config):
        self.name, self.host, self.bind, self.port, self.source = config
        self.track = Track()
        self.observers = set()
        self.started = time.monotonic()
        self.sock = None
        self.task = None
        if self.name == MTC:
            self.task = asyncio.create_task(self.listen_midi())
            return
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setblocking(False)
            # Never use REUSEADDR/REUSEPORT or displace existing Art-Net software.
            sock.bind((self.bind, self.port))
            asyncio.get_running_loop().add_reader(sock.fileno(), self.receive)
        except BaseException:
            sock.close()
            raise
        self.sock = sock

    def receive(self):
        for _ in range(32):
            try:
                payload, addr = self.sock.recvfrom(1025)
                if len(payload) > 1024:
                    continue
                if self.name == ART:
                    for observe in self.observers:
                        observe(payload, addr[0], self.bind)
                if addr[0] != self.host:
                    continue
                now = time.time()
                if self.name == ART:
                    tc = art(payload, self.source)
                    if tc:
                        self.track.update(tc, now)
                else:
                    path, args = osc.decode(payload)
                    if (
                        path != "/stagewatch/ma3"
                        or len(args) != 1
                        or not isinstance(args[0], str)
                    ):
                        continue
                    pair = args[0].split("|")
                    if len(pair) == 2:
                        self.track.data = dict(
                            sequence=pair[0][:80], cue=pair[1][:80], received=now
                        )
                        self.track.last = now
            except OSError:
                return
            except ValueError:
                continue

    async def listen_midi(self):
        proc = None
        try:
            proc = await helper(str(self.source))
            while True:
                line = await proc.stdout.readline()
                if not line:
                    break
                tc = json.loads(line)
                if len(tc) == 6 and all(type(n) == int for n in tc):
                    try:
                        self.track.update(tc, time.time())
                    except ValueError:
                        continue
        except (OSError, ValueError, TypeError):
            pass
        finally:
            self.track.error = "CoreMIDI-Quelle oder Helper nicht verfügbar"
            if proc:
                await stop(proc)

    def close(self):
        if self.sock:
            asyncio.get_running_loop().remove_reader(self.sock.fileno())
            self.sock.close()
        if self.task:
            self.task.cancel()


def configuration(name, d):
    opt = d.get("options", {})
    if name == MTC:
        uid = int(opt["midi_uid"])
        if not -2147483648 <= uid <= 2147483647:
            raise ValueError
        return (name, None, None, None, uid)
    local = ipaddress.IPv4Address(opt["listen_ip"])
    sender = ipaddress.IPv4Address(d["host"])
    if (
        local.is_unspecified
        or local.is_multicast
        or sender.is_unspecified
        or sender.is_multicast
    ):
        raise ValueError
    stream = int(opt.get("art_stream") or 0)
    if not 0 <= stream <= 255:
        raise ValueError
    number = 6454 if name == ART else port(opt["ma_port"])
    return (name, str(sender), str(local), number, stream)


_receivers = {}
_errors = {}
_sources = {}


def reconcile(items):
    """The owner passes only active, non-demo devices. Close on removal or pause."""
    active = {qlab_access.origin(d) for d in items
              if QLAB in d["checks"] and not d.get("maintenance")}
    for key in qlab_access.observed.keys() - active:
        qlab_access.observed.pop(key)
    wanted = set()
    _sources.clear()
    for d in items:
        if d.get("maintenance") or "Demo" in d["checks"]:
            continue
        for name in set(d["checks"]) & {ART, MTC, MA}:
            try:
                key = configuration(name, d)
                wanted.add(key)
                if name in (MTC, ART):
                    _sources[d["id"], name] = (
                        d["production"],
                        key,
                        d["options"].get("tc_group", "").strip(),
                    )
            except (KeyError, ValueError, TypeError):
                continue
    for key in list(_receivers):
        obj = _receivers[key]
        if key not in wanted or (
            obj.track.error and time.monotonic() - obj.started >= 30
        ):
            _receivers.pop(key).close()
    _errors.clear()
    for key in sorted(wanted - set(_receivers)):
        if len(_receivers) >= MAX_LISTENERS:
            break
        try:
            _receivers[key] = Receiver(key)
        except OSError as exc:
            _errors[key] = (
                "UDP-Port belegt. Bestehende Anwendung hat Vorrang."
                if exc.errno == errno.EADDRINUSE
                else "Lokale IPv4 oder UDP-Port nicht bindbar"
            )


async def helper(arg):
    path = os.getenv("STAGEWATCH_MTC_HELPER") or str(
        Path(__file__).parent.parent / ".venv" / "StageWatchMTC"
    )
    return await asyncio.create_subprocess_exec(
        path,
        arg,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=16384,
    )


async def stop(proc):
    if proc.returncode is None:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
    await proc.wait()


def compare(a, b):
    """Signed frame offset a-b, projected to the same receive time."""
    dt = a["received"] - b["received"]
    if a["rate"] != b["rate"] or abs(dt) > 0.2:
        return None
    for tc in (a, b):
        if tc.get("running") != "true" or (
            tc.get("jumped") is not None and tc["received"] - tc["jumped"] < 0.5
        ):
            return None
    rate = RATES[a["rate"]]
    frames = a["frames"] - b["frames"] - dt * rate
    if abs(frames) > rate * 3600 * 12:
        return None
    return dict(
        frames=round(frames, 1),
        ms=round(1000 * frames / rate),
        dt=round(1000 * abs(dt)),
    )


def overview(pid, now):
    readings = []
    refs = {}
    for (device, name), (production, key, group) in _sources.items():
        if production != pid:
            continue
        info = (
            _receivers[key].track.snapshot(name, now)["metrics"]
            if key in _receivers
            else {"Hinweis": _errors.get(key, "Kein Empfänger")}
        )
        row = dict(id=device, name=name, metrics=info)
        readings.append(row)
        if group and info.get("running") == "true":
            ref = refs.setdefault(group, (device, key, info))
            if key != ref[1]:
                diff = compare(info, ref[2])
                if diff is not None:
                    row["difference"] = dict(id=ref[0], name=ref[1][0], **diff)
    return readings


def install(app):
    lock = asyncio.Lock()

    @app.get("/api/show/timecode/{pid}")
    async def current(pid: int):
        return overview(pid, time.time())

    @app.get("/api/show/midi")
    async def sources():
        if lock.locked():
            return {"sources": [], "reason": "Abfrage läuft"}
        try:
            async with lock:
                proc = await helper("list")
                try:
                    line = await asyncio.wait_for(proc.stdout.readline(), 2)
                    return {"sources": json.loads(line)}
                finally:
                    await stop(proc)
        except (OSError, asyncio.TimeoutError, ValueError):
            return {"sources": [], "reason": "CoreMIDI-Helper nicht verfügbar"}


async def probe(name, d, c, batch):
    try:
        if name == QLAB:
            return await asyncio.wait_for(qlab(d["host"], d.get("options", {}), qlab_access.origin(d)), 2)
        key = configuration(name, d)
        if key not in _receivers:
            return reading(
                Hinweis=_errors.get(key, "Empfänger inaktiv oder Limit erreicht")
            )
        result = _receivers[key].track.snapshot(name, time.time())
        if key[1]:
            result["metrics"].update(sender=key[1], interface=key[2])
        return result
    except (KeyError, TypeError, ValueError, AttributeError, asyncio.LimitOverrunError):
        return reading(Hinweis="Konfiguration oder Protokollantwort ungültig")
    except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError):
        return reading(comm="error", Hinweis="QLab-Verbindung fehlgeschlagen")
