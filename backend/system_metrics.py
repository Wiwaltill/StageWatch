"""Read-only local host telemetry. No CLI command receives user-supplied values."""

import asyncio
import ctypes
import functools
import json
import logging
import math
import os
import re
import socket
import subprocess
import sys
import time
from collections import deque
from typing import Optional

import psutil
from . import light_agent
from .local_apps import app_label
from fastapi import HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .networks import active_subnets

MAC = sys.platform == "darwin"
INTERVAL = 5
ALIASES = {
    "QLab": {"qlab"},
    "Companion": {"companion", "bitfocus companion"},
    "Show-Timer": {"show-timer", "showtimer", "show timer"},
    "Wireless Workbench": {
        "wireless workbench",
        "wireless workbench 7",
        "wireless workbench 6",
    },
    "Super Timecode Converter": {"super timecode converter", "supertimecode converter", "supertimecodeconverter"},
    "Multiview": {"multiview", "ndi-multiview", "ndi multiview", "ndimultiview"},
    "StageWatch": set(),
}
SIGNALS = ("cpu", "gpu", "ram", "net", "ssd", "pressure", "thermal", "power")
TITLES = (
    "CPU",
    "GPU",
    "Arbeitsspeicher",
    "Netzwerkauslastung",
    "SSD frei",
    "Speicherdruck",
    "Thermik",
    "Netzversorgung",
)


class Limit(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    warning: Optional[float] = Field(None, ge=0)
    error: Optional[float] = Field(None, ge=0)
    delay: int = Field(30, ge=0, le=3600)
    hysteresis: float = Field(0, ge=0)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    apps: list[str] = Field(default_factory=lambda: list(ALIASES), max_length=32)
    limits: dict[str, Limit] = {
        "cpu": Limit(warning=80, error=95, hysteresis=3),
        "gpu": Limit(warning=85, hysteresis=3),
        "ram": Limit(),
        "net": Limit(warning=75, error=90, hysteresis=3),
        "ssd": Limit(warning=100, error=30, hysteresis=5),
        "pressure": Limit(warning=1, error=2, delay=5),
        "thermal": Limit(warning=2, error=3, delay=0),
        "power": Limit(warning=1, delay=5),
    }

    @model_validator(mode="after")
    def validate_settings(self):
        if any(not x.strip() or len(x) > 160 for x in self.apps) or len(
            set(self.apps)
        ) != len(self.apps):
            raise ValueError("Anwendungsliste prüfen")
        self.apps = list(dict.fromkeys(app_label(name) for name in self.apps))
        if set(self.limits) != set(SIGNALS):
            raise ValueError("Unvollständige Grenzwerte")
        for key, x in self.limits.items():
            if x.warning is not None and x.error is not None:
                if x.warning == x.error or (x.warning > x.error) != (key == "ssd"):
                    raise ValueError("Warn- und Fehlergrenze prüfen")
        return self


def optional(fn, *args):
    try:
        return fn(*args)
    except (
        OSError,
        ValueError,
        psutil.Error,
        subprocess.SubprocessError,
        AttributeError,
        NotImplementedError,
    ):
        return None


def sysctl(key):
    if not MAC:
        return None
    buf = ctypes.create_string_buffer(128)
    size = ctypes.c_size_t(len(buf))
    if (
        ctypes.CDLL(None).sysctlbyname(key.encode(), buf, ctypes.byref(size), None, 0)
        == 0
    ):
        value = buf.raw[: size.value]
        return (
            value.rstrip(b"\x00").decode("ascii")
            if key.endswith((".name", ".brand_string"))
            else int.from_bytes(value, "little")
        )


@functools.lru_cache(maxsize=1)
def cpu_model():
    return optional(sysctl, "machdep.cpu.brand_string")


@functools.lru_cache(maxsize=1)
def core_types():
    names = {}
    for i in range(4):
        name = optional(sysctl, f"hw.perflevel{i}.name")
        count = optional(sysctl, f"hw.perflevel{i}.logicalcpu")
        if name and count:
            names[name] = count
    return names


def thermal():
    """NSProcessInfo.thermalState via public Objective-C runtime."""
    if not MAC:
        return None
    c = ctypes
    c.CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")
    objc = c.CDLL("/usr/lib/libobjc.A.dylib")
    ptr = c.c_void_p

    def call(name, out, *args):
        return c.CFUNCTYPE(out, *args)((name, objc))

    cls = call("objc_getClass", ptr, c.c_char_p)(b"NSProcessInfo")
    sel = call("sel_registerName", ptr, c.c_char_p)
    pool = call("objc_autoreleasePoolPush", ptr)()
    try:
        info = call("objc_msgSend", ptr, ptr, ptr)(cls, sel(b"processInfo"))
        if info:
            state = call("objc_msgSend", c.c_long, ptr, ptr)(info, sel(b"thermalState"))
            if state in range(4):
                return state
    finally:
        call("objc_autoreleasePoolPop", None, ptr)(pool)


def gpu():
    if not MAC or os.uname().machine != "arm64":
        return None
    data = subprocess.check_output(
        ["/usr/sbin/ioreg", "-r", "-c", "IOAccelerator", "-d", "1"],
        stderr=subprocess.DEVNULL,
        timeout=1,
    )
    values = re.findall(rb'"Device Utilization %"\s*=\s*(\d+)\b', data)
    if len(values) == 1 and 0 <= int(values[0]) <= 100:
        return int(values[0])


def power():
    if not MAC:
        return None
    raw = subprocess.check_output(
        ["/usr/bin/pmset", "-g", "batt"], timeout=1, stderr=subprocess.DEVNULL
    )
    parts = raw.split(b";")
    return parts[1].strip().decode() if len(parts) > 1 else None


def delta(current, previous, seconds):
    if previous is None or seconds <= 0 or seconds > INTERVAL * 3 or current < previous:
        return None
    return round((current - previous) / seconds, 2)


def mac_link_bytes():
    """Darwin psutil can expose truncated counters. Read each link once, not each IP."""
    raw = subprocess.check_output(
        ["/usr/sbin/netstat", "-ibn"], timeout=1, stderr=subprocess.DEVNULL,
        env={"LC_ALL": "C"},
    )
    totals = {}
    for line in raw.decode("ascii", "replace").splitlines():
        fields = line.split()
        if len(fields) not in (10, 11) or not fields[2].startswith("<Link#"):
            continue
        rx, tx = fields[-5], fields[-2]
        if rx.isdigit() and tx.isdigit():
            totals[fields[0].rstrip("*")] = (int(rx), int(tx))
    return totals


def links(previous, counters, stats, addresses, seconds):
    result = []
    for name in sorted(set(stats) | set(counters) | set(addresses)):
        info = stats.get(name)
        speed = info.speed if info and info.speed > 0 else None
        values = counters.get(name)
        old = previous.get(name)
        entry = dict(
            name=name,
            speed=speed,
            up=info.isup if info else None,
            ip=[
                a.address for a in addresses.get(name, []) if a.family == socket.AF_INET
            ],
        )
        for key in ["errin", "errout", "dropin", "dropout", "bytes_recv", "bytes_sent"]:
            entry[key] = getattr(values, key, None)
        for key, attr in [("rx", "bytes_recv"), ("tx", "bytes_sent")]:
            bps = (
                delta(getattr(values, attr), getattr(old, attr, None), seconds)
                if values
                else None
            )
            rate = round(bps * 8 / 1e6, 4) if bps is not None else None
            entry[key] = rate
            entry[key + "Pct"] = (
                round(rate * 100 / speed, 2) if speed and rate is not None else None
            )
        result.append(entry)
    return result


def throughput(interfaces, direction):
    """Total Mbit/s over active hardware links, excluding virtual duplicates."""
    rates = [
        i[direction]
        for i in interfaces
        if i["up"] and re.fullmatch(r"en\d+|en[opsx]\w+|eth\d+|wl\w+", i["name"])
    ]
    if rates and None not in rates:
        return round(sum(rates), 4)


class Processes:
    def __init__(self):
        self.previous = {}
        self.last_start = {}
        self.restarts = {}

    def read(self, names, dt, now):
        rows = {}
        for proc in psutil.process_iter(["name", "ppid"]):
            if proc.info["name"]:
                rows[proc.pid] = proc
        costs = {}
        result = {}
        children = {}
        for pid, p in rows.items():
            children.setdefault(p.info["ppid"], set()).add(pid)
        for name in names:
            aliases = ALIASES.get(name, {name.casefold()})
            roots = {
                pid for pid, p in rows.items() if p.info["name"].casefold() in aliases
            }
            if name == "StageWatch":
                roots = {os.getpid()}
            members = set()
            todo = list(roots)
            while todo:
                key = todo.pop()
                if key not in members:
                    members.add(key)
                    todo.extend(children.get(key, ()))
            start = []
            cpu = []
            ram = []
            for pid in members:
                if pid not in rows:
                    continue
                try:
                    p = rows[pid]
                    with p.oneshot():
                        born = p.create_time()
                        if pid in roots:
                            start.append(born)
                        ram.append(p.memory_info().rss)
                        t = p.cpu_times()
                        key = (pid, born)
                        costs[key] = t.user + t.system
                        rate = delta(costs[key], self.previous.get(key), dt)
                        if rate is not None:
                            cpu.append(rate)
                except (psutil.Error, OSError):
                    continue
            born = min(start) if start else None
            if born and self.last_start.get(name, born) != born:
                self.restarts[name] = self.restarts.get(name, 0) + 1
            if born:
                self.last_start[name] = born
            result[name] = dict(
                name=name,
                pids=sorted(roots),
                processes=len(members),
                uptime=round(now - born) if born else None,
                stopped=not roots and name in self.last_start,
                cpu=round(sum(cpu) * 100, 1) if cpu else None,
                ram=sum(ram) if ram else None,
                restarts=self.restarts.get(name, 0),
            )
        self.previous = costs
        return result


class LocalCollector:
    def __init__(self):
        self.processes = Processes()
        self.network = {}
        self.wide_links = set()
        self.disk = None
        self.last = 0
        self.ac = False
        self.cores = []

    def read(self, names):
        stamp = time.monotonic()
        dt = stamp - self.last
        now = int(time.time())
        vm = psutil.virtual_memory()
        swap = optional(psutil.swap_memory)
        disk = optional(psutil.disk_io_counters)
        root = psutil.disk_usage("/")
        volumes = []
        for entry in optional(psutil.disk_partitions) or []:
            if entry.mountpoint.startswith("/Volumes/") and entry.device.startswith(
                "/dev/"
            ):
                size = optional(psutil.disk_usage, entry.mountpoint)
                if size:
                    volumes.append(
                        dict(name=entry.mountpoint, total=size.total, free=size.free)
                    )
        battery = optional(psutil.sensors_battery)
        if battery and battery.power_plugged:
            self.ac = True
        loss = (
            int(not battery.power_plugged)
            if battery and self.ac and battery.power_plugged is not None
            else None
        )
        current = optional(psutil.net_io_counters, True, False) or {}
        if MAC:
            totals = optional(mac_link_bytes) or {}
            wide = current.keys() & totals.keys()
            for name in wide:
                rx, tx = totals[name]
                current[name] = current[name]._replace(bytes_recv=rx, bytes_sent=tx)
            # Never compute a rate across two different counter sources.
            for name in wide ^ self.wide_links:
                self.network.pop(name, None)
            self.wide_links = wide
        stats = optional(psutil.net_if_stats) or {}
        addresses = optional(psutil.net_if_addrs) or {}
        self.subnets = active_subnets(stats, addresses)
        nets = links(
            self.network,
            current,
            stats,
            addresses,
            dt,
        )
        usages = [i[k] for i in nets for k in ("rxPct", "txPct") if i[k] is not None]
        cores = psutil.cpu_times(percpu=True)
        percentages = []
        if len(cores) == len(self.cores) and 0 < dt < INTERVAL * 3:
            for a, b in zip(cores, self.cores):
                elapsed = sum(a) - sum(b)
                if elapsed <= 0:
                    break
                percentages.append(
                    round(max(0, min(100, 100 * (1 - (a.idle - b.idle) / elapsed))), 1)
                )
        if len(percentages) != len(cores):
            percentages = []
        cpu = round(sum(percentages) / len(percentages), 1) if percentages else None
        pressure = {1: 0, 2: 1, 4: 2}.get(
            optional(sysctl, "kern.memorystatus_vm_pressure_level")
        )
        result = dict(
            stamp=now,
            cpu=cpu,
            cores=percentages,
            count=len(cores),
            model=cpu_model(),
            coreTypes=core_types(),
            gpu=optional(gpu),
            ram=round(100 * (1 - vm.available / vm.total), 1),
            total=vm.total,
            available=vm.available,
            pressure=pressure,
            swap=swap.used if swap else None,
            free=root.free,
            ssd=root.free / 1e9,
            totalDisk=root.total,
            volumes=volumes,
            battery=battery.percent if battery else None,
            ac=battery.power_plugged if battery else None,
            charging=optional(power),
            power=loss,
            thermal=optional(thermal),
            boot=optional(psutil.boot_time),
            links=nets,
            rx=throughput(nets, "rx"),
            tx=throughput(nets, "tx"),
            net=max(usages, default=None),
            apps=optional(self.processes.read, names, dt, now),
        )
        for direction in ("read", "write"):
            attr = direction + "_bytes"
            result[direction] = (
                delta(getattr(disk, attr), getattr(self.disk, attr, None), dt)
                if disk
                else None
            )
        self.last, self.network, self.disk, self.cores = stamp, current, disk, cores
        return result


class History:
    """One hour of raw samples and a bounded archive of 5-minute maxima."""

    def __init__(self):
        self.raw = deque(maxlen=720)
        days = os.getenv("STAGEWATCH_HISTORY_DAYS", "30")
        retention = int(days) if days in {"1", "3", "7", "14", "30"} else 30
        self.archive = deque(maxlen=retention * 24 * 12)
        self.peaks = {}

    def append(self, s):
        point = {"stamp": s["stamp"], **{k: s[k] for k in ("cpu", "gpu", "ram", "net")}}
        # Sum simultaneous measurements before downsampling. RX and TX may
        # peak at different times in one bucket. Missing is distinct from 0.
        if s.get("rx") is not None and s.get("tx") is not None:
            point["throughput"] = round(s["rx"] + s["tx"], 4)
        if len(self.raw) == self.raw.maxlen:
            old = self.raw[0]
            bucket = old["stamp"] // 300 * 300
            if not self.archive or self.archive[-1]["stamp"] != bucket:
                self.archive.append({"stamp": bucket})
            merge(self.archive[-1], old)
        self.raw.append(point)
        merge(self.peaks, point)

    def series(self, minutes):
        if not self.raw:
            return []
        since = self.raw[-1]["stamp"] - minutes * 60 if minutes else 0
        series = [p for p in [*self.archive, *self.raw] if p["stamp"] >= since]
        step = max(1, (len(series) + 359) // 360)
        result = []
        for i in range(0, len(series), step):
            out = {"stamp": series[i]["stamp"]}
            for point in series[i : i + step]:
                merge(out, point)
            result.append(out)
        return result


def merge(out, sample):
    for k, v in sample.items():
        if k != "stamp" and v is not None:
            out[k] = max(v, out.get(k, v))


def demo_series(minutes, now):
    """Deterministic example curves shared by demo windows, never archived."""
    end = int(now // INTERVAL) * INTERVAL
    span = min(max(minutes, 1), 360) * 60
    step = INTERVAL * math.ceil(span / (359 * INTERVAL))

    def point(t):
        cpu = 32 + 5 * math.sin(t / 85) + 2 * math.sin(t / 9) + 1.6 * math.sin(t)
        rate = 575 + 75 * math.sin(t / 42) + 35 * math.cos(t / 8) + 17 * math.cos(t)
        return dict(stamp=t, cpu=round(cpu, 1), throughput=round(rate, 1))

    return [point(t) for t in reversed(range(end, end - span - 1, -step))]


def dashboard_data(state, pid, minutes):
    """The dashboard needs no settings, process names or interface details."""
    now = int(time.time())
    demo, mode = state.db.execute(
        "SELECT demo,mode FROM productions WHERE id=?", (pid,)
    ).fetchone()
    chart, sample = [], None
    if mode == "active":
        if demo:
            chart = demo_series(minutes, now)
            sample = chart[-1]
        else:
            history = state.host_history.get(pid)
            if history and history.raw:
                # The last bucket may contain a peak, not the current reading.
                chart = history.series(minutes)
                sample = history.raw[-1]
    return dict(demo=bool(demo), now=now, chart=chart, sample=sample)


class Trigger:
    def __init__(self):
        self.level = None
        self.pending = None
        self.since = 0

    def evaluate(self, key, value, limit, now):
        if value is None:
            self.pending = None
            self.since = now
            return self.level
        sign = -1 if key == "ssd" else 1
        target = None
        if limit.warning is not None and value * sign >= limit.warning * sign - (
            limit.hysteresis if self.level else 0
        ):
            target = "warning"
        if limit.error is not None and value * sign >= limit.error * sign - (
            limit.hysteresis if self.level in ("error", "critical") else 0
        ):
            target = "critical" if key == "thermal" else "error"
        if self.pending != target:
            self.pending = target
            self.since = now
        if now - self.since >= limit.delay:
            self.level = target
        return self.level


def configure(db):
    with db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS system_settings(
            pid INTEGER PRIMARY KEY REFERENCES productions(id) ON DELETE CASCADE,
            settings TEXT NOT NULL)"""
        )


def config(db, pid):
    row = db.execute(
        "SELECT settings FROM system_settings WHERE pid=?", (pid,)
    ).fetchone()
    return Settings.model_validate_json(row[0]) if row else Settings()


def active_ids(db):
    return {
        r[0]
        for r in db.execute("SELECT id FROM productions WHERE demo=0 AND mode='active'")
    }


def alerts(db, pid, s, settings, triggers):
    now = s["stamp"]
    levels = {}
    for i, k in enumerate(SIGNALS):
        device = -501 - i
        row = db.execute(
            "SELECT id,level FROM incidents WHERE device=? AND production=? AND end IS NULL",
            (device, pid),
        ).fetchone()
        trigger = triggers.setdefault(k, Trigger())
        if row and trigger.level is None and trigger.since == 0:
            trigger.level = row[1]
        level = trigger.evaluate(k, s[k], settings.limits[k], now)
        if level:
            levels[k] = level
        if row and row[1] == level:
            continue
        if row:
            db.execute(
                "UPDATE incidents SET end=?,closure='Systemgrenze geändert' WHERE id=?",
                (now, row[0]),
            )
        if level:
            db.execute(
                "INSERT INTO incidents(production,device,name,level,reason,start,phase) VALUES(?,?,?,?,?,?,?)",
                (
                    pid,
                    device,
                    "Mac · " + TITLES[i],
                    level,
                    "Systemgrenze erreicht",
                    now,
                    "System",
                ),
            )
    return levels


async def monitor(state):
    configure(state.db)
    state.system_summary = {}
    state.host_latest = {}
    state.host_history = {}
    state.host_alarms = {}
    state.host_triggers = {}
    source = LocalCollector()
    while True:
        try:
            db = state.db
            active = active_ids(db)
            targets = {
                r[0]: config(db, r[0]) for r in db.execute("SELECT id FROM productions")
            }
            names = {name for settings in targets.values() for name in settings.apps}
            sample = await asyncio.to_thread(source.read, names)
            if db is not state.db:
                continue
            subnets = getattr(source, "subnets", {})
            if subnets != getattr(state, "subnets", {}):
                state.subnets = subnets
                state.round_id += 1
            state.host_latest = sample
            state.system_summary = {
                k: sample.get(k) for k in ("stamp", *SIGNALS, "rx", "tx")
            }
            # Closed productions keep their past charts, but receive no new points.
            valid = active & active_ids(db)
            with db:
                for pid in list(state.host_history):
                    if pid not in targets:
                        state.host_history.pop(pid)
                for pid in set(state.host_alarms) - valid:
                    state.host_alarms.pop(pid, None)
                    state.host_triggers.pop(pid, None)
                    db.execute(
                        "UPDATE incidents SET end=?,closure='Überwachung pausiert' WHERE production=? AND device BETWEEN -508 AND -501 AND end IS NULL",
                        (sample["stamp"], pid),
                    )
                for pid in valid:
                    state.host_history.setdefault(pid, History()).append(sample)
                    state.host_alarms[pid] = alerts(
                        db,
                        pid,
                        sample,
                        targets[pid],
                        state.host_triggers.setdefault(pid, {}),
                    )
        except Exception as exc:
            logging.warning("Systemmessung ausgefallen (%s)", type(exc).__name__)
        await asyncio.sleep(INTERVAL)


def install(app):
    def validate(pid):
        if not app.state.db.execute(
            "SELECT 1 FROM productions WHERE id=?", (pid,)
        ).fetchone():
            raise HTTPException(404, "Produktion fehlt")

    @app.get("/api/system/apps")
    async def processes(request: Request):
        if not request.client or request.client.host not in ("127.0.0.1", "::1"):
            raise HTTPException(403, "Nur lokal")

        def candidates():
            return sorted(
                {
                    app_label(p.info["name"])
                    for p in psutil.process_iter(["name", "exe"])
                    if p.info["name"]
                    and ".app/Contents/MacOS/" in (p.info["exe"] or "")
                }
            )

        return await asyncio.to_thread(candidates)

    @app.get("/api/system/{pid}")
    async def read(pid: int, minutes: int = 5, dashboard: bool = False):
        validate(pid)
        state = app.state
        if not hasattr(state, "host_latest"):
            raise HTTPException(503, "Systemmessung startet")
        if dashboard:
            return dashboard_data(state, pid, minutes)
        settings = config(state.db, pid)
        active = pid in active_ids(state.db)
        snapshot = state.host_latest.copy()
        if snapshot.get("apps") is not None:
            snapshot["apps"] = {
                name: snapshot["apps"][name]
                for name in settings.apps
                if name in snapshot["apps"]
            }
        hist = state.host_history.get(pid)
        return dict(
            lights=light_agent.performance(
                json.loads(row[0]) for row in state.db.execute(
                    "SELECT config FROM devices WHERE json_extract(config, '$.production')=?", (pid,)
                )
            ) if active else [],
            sample=snapshot,
            active=active,
            config=settings.model_dump(),
            chart=hist.series(minutes) if hist else [],
            peaks=hist.peaks if hist else {},
            levels=state.host_alarms.get(pid, {}) if active else {},
        )

    @app.post("/api/system/{pid}")
    async def save(pid: int, settings: Settings):
        validate(pid)
        with app.state.db:
            app.state.db.execute(
                "INSERT OR REPLACE INTO system_settings(pid,settings) VALUES(?,?)",
                (pid, settings.model_dump_json()),
            )
        app.state.host_triggers.pop(pid, None)
        return True
