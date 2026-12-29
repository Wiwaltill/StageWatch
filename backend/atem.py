"""One receive-only ATEM state subscription per active IPv4 address."""
import asyncio
import socket
import struct
from time import time
from ipaddress import IPv4Address

HELLO = bytes.fromhex("1014 53ab 0000 0000 003a 0000 01000000 00000000")
sessions = {}


def text(data):
    return data.split(b"\0", 1)[0].decode("utf8", "replace").strip()


class State:
    def __init__(self):
        self.inputs = {}
        self.buses = {}
        self.disks = {}
        self.working = None
        self.common = {}
        self.rec = {}
        self.complete = False
        self.started = None
        self.last_duration = None

    def update(self, tag, data):
        if tag == b"InCm":
            self.complete = True
        elif tag == b"_pin":
            self.common["model"] = text(data[:40])
        elif tag == b"InPr":
            source, long, short = struct.unpack_from(">H20s4s", data)
            self.inputs[source] = text(long) or text(short)
        elif tag in (b"PrgI", b"PrvI"):
            me, source = struct.unpack_from(">BxH", data)
            if me < 2:
                key = "program" if tag == b"PrgI" else "preview"
                self.buses[key + ("2" if me else "")] = source
        elif tag == b"ISOi":
            self.rec["iso_enabled"] = str(bool(data[0])).lower()
        elif tag == b"RMSu":
            self.working = struct.unpack_from(">I", data, 128)[0]
        elif tag == b"RTMD":
            disk, flags = struct.unpack_from(">I4xH", data)
            if flags & 32:
                self.disks.pop(disk, None)
            else:
                self.disks[disk] = flags, text(data[10:74])
        elif tag == b"RTMR":
            h, m, s = struct.unpack_from("BBB", data)
            if m < 60 and s < 60 and self.rec.get("recording") != "false":
                elapsed = 3600 * h + 60 * m + s
                if elapsed != self.last_duration:
                    candidate = int(time()) - elapsed
                    # Ignore whole-second rounding jitter and repeated samples.
                    if self.started is None or abs(candidate - self.started) > 1:
                        self.started = candidate
                    self.last_duration = elapsed
        elif tag == b"RTMS":
            previous = self.rec.get("recording")
            flags = struct.unpack_from(">H", data)[0]
            # Stopping, no media and ambiguous states cannot confirm a STOP.
            self.rec["recording"] = "unknown"
            if flags == 2:
                self.rec["recording"] = "false"
            elif flags & 1 and not flags & ~0x803f:
                self.rec["recording"] = "true"
            if self.rec["recording"] != "true":
                self.started = self.last_duration = None
            elif previous == "false" and self.started is None:
                self.started = int(time())
            self.rec["recording_error"] = str(bool(flags & 0x803c)).lower()
            self.rec.pop("remaining_time_seconds", None)
            if len(data) >= 8:
                seconds = struct.unpack_from(">I", data, 4)[0]
                if seconds < 10**9:
                    self.rec["remaining_time_seconds"] = str(seconds)
            if flags == 0:
                self.rec["disk_connected"] = "false"
            else:
                self.rec.pop("disk_connected", None)

    def snapshot(self, iso):
        result = dict(self.common)
        for key, source in self.buses.items():
            if not iso or not key.endswith("2"):
                result[key] = self.inputs.get(source) or f"Quelle {source}"
        if iso:
            result.update(self.rec)
            if self.rec.get("recording") == "true" and self.started is not None:
                result["recording_started_at"] = self.started
                hours, rest = divmod(max(0, int(time()) - self.started), 3600)
                result["recording_time"] = f"{hours:02}:{rest // 60:02}:{rest % 60:02}"
            disk = self.disks.get(self.working)
            if not disk:
                active = [d for d in self.disks.values() if d[0] & 12]
                if len(active) == 1:
                    disk = active[0]
            if result.get("disk_connected") == "false":
                result["volume"] = ""
            elif disk:
                flags, result["volume"] = disk
                # RTMD flags can coexist (active + recording = 0x0c).
                if flags & 2:
                    result["disk_status"] = "Unformatiert"
                    result["disk_error"] = "true"
                elif flags & ~0x0f:
                    result["disk_status"] = "Unbekannt"
                elif flags & 8:
                    result["disk_status"] = "Aufnahme"
                elif flags & 4:
                    result["disk_status"] = "Aktiv"
                elif flags & 1:
                    result["disk_status"] = "Bereit"
                else:
                    result["disk_status"] = "Unbekannt"
                if flags & 13:
                    result["disk_connected"] = "true"
            elif self.working is not None:
                result["volume"] = ""
        return result


class Session(asyncio.DatagramProtocol):
    transport = timer = sequence = session_id = None
    closed = False

    def __init__(self, host):
        self.host = host
        self.ready = asyncio.Event()
        self.state = State()

    def connection_made(self, transport):
        self.transport = transport
        if self.closed:
            transport.close()
            return
        self.expire_after(4)
        transport.sendto(HELLO)

    def expire_after(self, seconds):
        if self.timer:
            self.timer.cancel()
        self.timer = asyncio.get_running_loop().call_later(seconds, self.close)

    def close(self):
        if sessions.get(self.host) is self:
            del sessions[self.host]
        self.closed = True
        if self.timer:
            self.timer.cancel()
        if self.transport:
            self.transport.close()
        self.ready.set()

    def error_received(self, exc):
        self.close()

    def datagram_received(self, packet, addr):
        if self.closed or len(packet) < 12:
            return
        header, sid, seq = struct.unpack_from(">HH6xH", packet)
        if header & 2047 != len(packet):
            return
        if header & 0x1000:
            if self.sequence is not None or len(packet) != 20 or packet[12] != 2:
                self.close()
                return
            self.sequence = seq
        elif header & 0x0800 and self.sequence is not None:
            # The switcher can assign its final session ID after the handshake.
            if self.session_id not in (None, sid):
                return
            self.session_id = sid
            distance = (seq - self.sequence) % 32768
            if distance == 1:
                pos = 12
                try:
                    while pos < len(packet):
                        size, tag = struct.unpack_from(">H2x4s", packet, pos)
                        if size < 8 or pos + size > len(packet):
                            raise ValueError()
                        self.state.update(tag, packet[pos+8:pos+size])
                        pos += size
                except (ValueError, struct.error, IndexError):
                    self.close()
                    return
                self.sequence = seq
                if self.state.complete:
                    self.expire_after(3)
                    self.ready.set()
            elif 1 < distance < 16384:
                # A missing delta invalidates all subsequent state.
                self.close()
                return
        else:
            return
        self.transport.sendto(struct.pack(">HHH6x", 0x800c, sid, self.sequence))


async def read(host, iso):
    ip = IPv4Address(host)
    if ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        return None
    host = str(ip)
    session = sessions.get(host)
    if session is None:
        session = sessions[host] = Session(host)
        try:
            await asyncio.get_running_loop().create_datagram_endpoint(
                lambda: session, remote_addr=(host, 9910), family=socket.AF_INET
            )
        except (OSError, asyncio.CancelledError):
            session.close()
            raise
    await session.ready.wait()
    return None if session.closed else session.state.snapshot(iso)


def reconcile(items):
    active = {
        d["host"] for d in items
        if not d.get("maintenance") and {"ATEM", "ATEM ISO"}.intersection(d["checks"])
    }
    for host in sessions.keys() - active:
        sessions[host].close()
