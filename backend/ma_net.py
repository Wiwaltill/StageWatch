"""Receive-only MA-Net3, default base and session index zero, observed on onPC 2.5.1.1."""
import asyncio
import socket
import time

ADMIN = "236.4.1.0"
SESSION = "236.4.1.1"
readers = {}
retry = {}


def station(packet):
    if len(packet) != 268 or packet[:4] != b"BS\x08\x81":
        return None
    try:
        fields = [packet[a:b].split(b"\0", 1)[0].decode("utf8")
                  for a, b in ((56, 88), (88, 120), (120, 184), (184, 216))]
    except UnicodeError:
        return None
    if not fields[0] or not all(v.isprintable() for v in fields):
        return None
    return dict(zip(("station", "location", "show", "session"), fields))


class Reader:
    def __init__(self, local):
        self.loop = asyncio.get_running_loop()
        self.sockets = []
        self.timer = None
        self.hosts = {}
        self.last = {}
        try:
            for group in (ADMIN, SESSION):
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self.sockets.append(sock)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                sock.bind((group, 30020))
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                                socket.inet_aton(group) + socket.inet_aton(local))
                sock.setblocking(False)
            self.timer = self.loop.call_later(0.25, self.drain)
        except OSError:
            self.close()
            raise

    def close(self):
        if self.timer:
            self.timer.cancel()
        for sock in self.sockets:
            sock.close()

    def drain(self):
        # One wake-up per quarter second, independent of the station frame rate.
        for sock, group in zip(self.sockets, (ADMIN, SESSION)):
            self.receive(sock, group)
        self.timer = self.loop.call_later(0.25, self.drain)

    def receive(self, sock, group):
        for _ in range(64):
            try:
                packet, addr = sock.recvfrom(269 if group == ADMIN else 28)
            except OSError:
                break
            self.accept(addr[0], group, packet)

    def accept(self, host, group, packet):
        if (host not in self.hosts or len(packet) < 28 or packet[:2] != b"BS"
                or packet[4:8] != b"\x01\x00\x1c\x00" or packet[8:12] != self.hosts[host]):
            return
        if group == SESSION:
            self.last[host, group] = time.monotonic()
        elif group == ADMIN and (info := station(packet)) is not None:
            self.last[host, group] = time.monotonic(), info

    def status(self, host):
        now = time.monotonic()
        result = {}
        for group, key, ttl in ((ADMIN, "admin", 5), (SESSION, "traffic", 3)):
            seen = self.last.get((host, group))
            if seen is None:
                result[key] = "unknown"
                continue
            stamp = seen[0] if group == ADMIN else seen
            result[key] = "ok" if now - stamp < ttl else "warning"
            if group == ADMIN and result[key] == "ok":
                result.update(seen[1])
        return result


def reconcile(wanted):
    for local in readers.keys() - wanted.keys():
        readers.pop(local).close()
    for local in retry.keys() - wanted.keys():
        del retry[local]
    for local, hosts in wanted.items():
        if local not in readers:
            if time.monotonic() < retry.get(local, 0):
                continue
            try:
                readers[local] = Reader(local)
            except OSError:
                retry[local] = time.monotonic() + 30
                continue
        reader = readers[local]
        for host in reader.hosts.keys() - hosts:
            for group in (ADMIN, SESSION):
                reader.last.pop((host, group), None)
        reader.hosts = {h: socket.inet_aton(h) for h in hosts}
