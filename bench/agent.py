"""Swift to Python on loopback only, without any production configuration."""
import asyncio
import secrets
import socket
import sys
from backend import light_agent as agent, light_pair


async def run():
    ip = "127.0.0.1"
    receiver = agent.Listener(ip)
    try:
        receiver.allowed = {ip}
        receiver.wanted = {ip: True}
        process = await asyncio.create_subprocess_exec(sys.argv[1], stdin=asyncio.subprocess.PIPE)
        code = secrets.token_hex(16)
        process.stdin.write((code + "\n").encode())
        process.stdin.close()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((ip, 0))
            sock.setblocking(False)
            for _ in range(25):
                challenge = ip + ":" + secrets.token_hex(16)
                sock.sendto(light_pair.signed(code, "SWD6:" + challenge), (ip, light_pair.PORT))
                try:
                    reply, addr = await asyncio.wait_for(
                        asyncio.get_running_loop().sock_recvfrom(sock, 256), 0.15)
                except asyncio.TimeoutError:
                    continue
                ack = light_pair.verify(code, challenge, ip, reply)
                assert ack and addr == (ip, light_pair.PORT)
                sock.sendto(ack, addr)
                break
        assert await process.wait() == 0
        await asyncio.sleep(.2)
        assert receiver.latest[ip][1] == ["1", "0", "30"]
        assert receiver.latest[ip][2]["parameters"] == "12:34:56 1024"
        assert receiver.latest[ip][3]["total"] > 0
        assert receiver.latest[ip][3]["wake"] == "off"
        print("StageWatch Agent: UDP-Übertragung an lokalen Python-Empfänger bestanden")
    finally:
        receiver.close()


if __name__ == "__main__":
    asyncio.run(run())
