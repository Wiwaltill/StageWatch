"""Swift to Python on loopback only, without any production configuration."""
import asyncio
import sys
from backend import light_agent as agent


async def run():
    ip = "127.0.0.1"
    receiver = agent.Listener(ip)
    try:
        receiver.allowed = {ip}
        receiver.wanted = {ip: True}
        process = await asyncio.create_subprocess_exec(sys.argv[1])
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
