"""One short-lived, explicitly started comparison between two local operators."""

import asyncio
import hashlib
import hmac
import secrets
import socket
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CONTEXT = b"StageWatch Light 0.7"
TIMEOUT = 120


class Enrollment:
    def __init__(self, parent, local, peer, save):
        self.parent = parent
        self.local = local
        self.peer = peer
        self.save = save
        self.identifier = secrets.token_hex(16)
        self.code = None
        self.agent_ready = False
        self.approved = asyncio.Event()
        self.until = time.monotonic() + TIMEOUT
        self.task = None

    def start(self, port):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            listener.setblocking(False)
            listener.bind((self.local, port))
            listener.listen(1)
            self.listener = listener
            self.task = asyncio.create_task(self.run())
            return listener.getsockname()[1]
        except Exception:
            listener.close()
            raise

    def cancel(self):
        self.task.cancel()
        self.listener.close()

    async def run(self):
        try:
            async with asyncio.timeout(TIMEOUT):
                loop = asyncio.get_running_loop()
                with self.listener:
                    while True:
                        conn, addr = await loop.sock_accept(self.listener)
                        if addr[0] == self.peer:
                            break
                        conn.close()
                with conn:
                    conn.setblocking(False)
                    await self.exchange(conn)
        except (OSError, ValueError, TimeoutError):
            return
        finally:
            self.code = None
            self.listener.close()

    async def exchange(self, conn):
        loop = asyncio.get_running_loop()

        async def receive():
            data = bytearray()
            while len(data) < 32:
                chunk = await loop.sock_recv(conn, 32 - len(data))
                if not chunk:
                    raise ConnectionError
                data.extend(chunk)
            return bytes(data)

        # Commit before the other public key arrives. Each session accepts one transcript.
        private = X25519PrivateKey.generate()
        public = private.public_key().public_bytes_raw()
        await loop.sock_sendall(conn, hashlib.sha256(CONTEXT + public).digest())
        other = await receive()
        shared = private.exchange(X25519PublicKey.from_public_bytes(other))
        material = HKDF(algorithm=hashes.SHA256(), length=53, salt=public + other,
                        info=CONTEXT).derive(shared)
        await loop.sock_sendall(conn, public)
        proof_key = material[16:48]
        self.code = "".join(ALPHABET[b & 31] for b in material[48:])
        if not hmac.compare_digest(await receive(), hmac.digest(proof_key, b"agent", "sha256")):
            return
        self.agent_ready = True
        await self.approved.wait()
        if self.save(material[:16].hex()):
            await loop.sock_sendall(conn, hmac.digest(proof_key, b"server", "sha256"))

    def status(self):
        if self.task.done() or time.monotonic() >= self.until:
            return {"status": "expired"}
        return dict(status="compare" if self.code else "waiting", code=self.code,
                    session=self.identifier, ready=self.agent_ready,
                    remaining=max(0, int(self.until - time.monotonic())))
