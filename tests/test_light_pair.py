import asyncio
import hashlib
import hmac
import re
import socket
import time
import secrets
import sqlite3
from ipaddress import IPv4Network
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend import light_agent, light_pair as pair, main, surfaces
from backend.inventory import Device
from tests.client import TestClient

SERVER = "10.0.0.5"
LIGHT = "10.0.0.4"
NEW = "10.0.0.8"


def parent(pid):
    return Device(production=pid, name="Licht-Mac", trade="Licht", kind="Rechner",
                  host=LIGHT, checks=["Ping"], options={"lightAgent": "1", "listen_ip": SERVER})


def test_pair_code_local_only_no_export(tmp_path, monkeypatch):
    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    with TestClient(main.app) as client:
        pid = client.post("/api/productions", json={"name": "Test"}).json()
        did = client.post("/api/devices", json=parent(pid).model_dump(mode="json")).json()
        base = f"/api/light-pair/{did}/"
        # Existing 0.6 binding must survive both status and enrollment requests.
        code = secrets.token_hex(16)
        identifier = secrets.token_hex(16)
        origin = "lighting:" + identifier
        surfaces.save_credential(origin, code)

        def seed():
            with main.app.state.db as db:
                db.execute("INSERT INTO preferences VALUES(?,?,?)",
                           (pid, pair.PREFIX + str(did), identifier))

        client.portal.call(seed)
        for action in ("status", "start"):
            assert client.post(base + action).json() == {"status": "paired"}
        assert client.post(base + "code").status_code == 404
        assert surfaces.credential(origin) == code
        assert client.portal.call(pair.enabled, main.app.state.db) == []
        export = client.get(f"/api/transfer/{pid}")
        assert export.is_success and code not in export.text and "lightPair" not in export.text
        monkeypatch.setattr(pair.access, "loopback", lambda _: False)
        assert client.post(base + "remove").status_code == 403
        assert client.post(base + "start").status_code == 403
        assert surfaces.credential(origin) == code
        monkeypatch.setattr(pair.access, "loopback", lambda _: True)
        assert client.post(base + "remove").is_success
        assert not surfaces.credential(origin)


def test_short_enrollment(tmp_path, monkeypatch):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from backend.light_enrollment import ALPHABET, CONTEXT, Enrollment

    monkeypatch.setenv("STAGEWATCH_DB", str(tmp_path / "test.sqlite"))
    monkeypatch.setattr(pair.discovery, "interfaces",
                        lambda: ({IPv4Network("10.0.0.0/8"): ["vlan3"]}, {SERVER}))
    start = Enrollment.start
    ports = []
    def loopback(self, port):
        self.local = self.peer = "127.0.0.1"
        ports.append(start(self, 0))
    monkeypatch.setattr(Enrollment, "start", loopback)
    with TestClient(main.app) as client:
        pid = client.post("/api/productions", json={"name": "Test"}).json()
        did = client.post("/api/devices", json=parent(pid).model_dump(mode="json")).json()
        base = f"/api/light-pair/{did}/"
        def post(action, session=None):
            return client.post(base + action, json={"session":session})
        first = post("start").json()
        assert first["status"] == "waiting" and not first["code"]
        assert post("confirm", first["session"]).status_code == 409
        assert post("cancel", first["session"]).is_success
        pending = post("start").json()
        assert post("confirm", first["session"]).status_code == 409
        with socket.create_connection(("127.0.0.1",ports[-1]), timeout=3) as sock:
            reader = sock.makefile("rb")
            commitment = reader.read(32)
            private = X25519PrivateKey.generate()
            public = private.public_key().public_bytes_raw()
            sock.sendall(public)
            other = reader.read(32)
            assert hashlib.sha256(CONTEXT + other).digest() == commitment
            shared = private.exchange(X25519PublicKey.from_public_bytes(other))
            data = HKDF(algorithm=hashes.SHA256(), length=53, salt=other+public, info=CONTEXT).derive(shared)
            status = post("status").json()
            assert status["code"] == "".join(ALPHABET[b & 31] for b in data[48:])
            assert re.fullmatch("[A-Z0-9]{5}", status["code"]) and not status["ready"]
            sock.sendall(hmac.digest(data[16:48], b"agent", "sha256"))
            for _ in range(50):
                if post("status").json()["ready"]:
                    break
                time.sleep(.01)
            assert post("confirm", pending["session"]).json() == {"status":"paired"}
            assert reader.read(32) == hmac.digest(data[16:48], b"server", "sha256")
        origin = client.portal.call(pair.credential_id, main.app.state.db, pid, did)
        assert surfaces.credential(origin) == data[:16].hex()
        assert post("remove").is_success


def test_replay_wrong_peer_and_tamper():
    code = secrets.token_hex(16)
    challenge = SERVER + ":" + secrets.token_hex(16)
    body = challenge + ":" + LIGHT + ":" + secrets.token_hex(16)
    proof = pair.signed(code, "SWA6:" + body)
    assert pair.verify(code, challenge, LIGHT, proof) == pair.signed(code, "SWC6:" + body)
    assert not pair.verify(code, challenge, NEW, proof)
    assert not pair.verify(code, SERVER + ":" + secrets.token_hex(16), LIGHT, proof)
    assert not pair.verify(code, challenge, LIGHT, proof[:-1])
    assert not pair.verify(secrets.token_hex(16), challenge, LIGHT, proof)


def test_authenticated_migration(monkeypatch):
    db = sqlite3.connect(":memory:")
    main.initialize(db)
    pid = db.execute("INSERT INTO productions(name,mode) VALUES('Test','active')").lastrowid
    main.initialize(db)
    p = parent(pid)
    did = db.execute("INSERT INTO devices(config) VALUES(?)", (p.model_dump_json(),)).lastrowid
    light_agent.linked_devices(db, did, p, {})
    db.execute("INSERT INTO preferences VALUES(?,?,?)", (pid, pair.PREFIX + str(did), "testing"))
    binding, = pair.enabled(db)
    code = secrets.token_hex(16)
    monkeypatch.setattr(surfaces, "credential", lambda origin: code)
    monkeypatch.setattr(pair.discovery, "interfaces", lambda: ({IPv4Network("10.0.0.0/8"): ["vlan3"]}, {SERVER}))
    responses = []
    calls = []

    class Socket:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def setblocking(self, value): pass
        def setsockopt(self, *args): pass
        def bind(self, addr): assert addr == (SERVER, 0)
        def sendto(self, payload, addr):
            if payload.startswith(b"SWD6:"):
                assert addr == ("10.255.255.255", pair.PORT)
                challenge = payload.decode().rsplit(":", 1)[0].split(":", 1)[1]
                for ip in peers:
                    proof = pair.signed(code, f"SWA6:{challenge}:{ip}:{secrets.token_hex(16)}")
                    responses.append((proof, (ip, pair.PORT)))
            else:
                assert payload.startswith(b"SWC6:") and addr == (NEW, pair.PORT)
        def recvfrom(self, size):
            if not responses: raise BlockingIOError
            return responses.pop()

    async def run():
        nonlocal peers
        state = SimpleNamespace(db=db, values={}, pending={})
        async def probe():
            return await pair.probe(state, lambda: calls.append(1), binding, True)
        with monkeypatch.context() as m:
            m.setattr(pair.socket, "socket", lambda *args: Socket())
            m.setattr(pair.asyncio, "sleep", AsyncMock())
            peers = ["192.168.1.9"]
            assert not await probe()
            peers = [NEW, LIGHT]
            assert not await probe()
            assert pair.group(db, pid, did)[1] == LIGHT
            peers = [NEW]
            assert await probe()
            assert await probe()
    peers = []
    asyncio.run(run())
    assert calls == [1]
    assert [d["host"] for d in main.devices(db) if d["production"] == pid] == [NEW]*3
    assert db.execute("SELECT COUNT(*) FROM incidents WHERE production=?", (pid,)).fetchone()[0] == 1
