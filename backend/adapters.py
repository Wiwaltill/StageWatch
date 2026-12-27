import asyncio
import platform
import time
from typing import NamedTuple


class Reading(NamedTuple):
    network: str = "unknown"
    communication: str = "unknown"
    operation: str = "unknown"


async def ping(device):
    bind = (
        ["-S" if platform.system() == "Darwin" else "-I", device["local_ip"]]
        if device.get("local_ip")
        else []
    )
    process = await asyncio.create_subprocess_exec(
        "/sbin/ping" if platform.system() == "Darwin" else "ping",
        "-n",
        "-c",
        "1",
        *bind,
        device["host"],
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        return Reading("ok" if await process.wait() == 0 else "error")
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def tcp(device):
    try:
        kwargs = (
            {"local_addr": (device["local_ip"], 0)} if device.get("local_ip") else {}
        )
        _, writer = await asyncio.open_connection(
            device["host"], device["port"], **kwargs
        )
    except ConnectionRefusedError:
        return Reading("ok", "error")
    except OSError:
        return Reading("unknown", "error")
    writer.close()
    await writer.wait_closed()
    return Reading("ok", "ok")


async def demo(device):
    # Gestaffelte Ausfälle, jeweils mehrere Prüfzyklen lang.
    phase = (device["id"] - 1 - int(time.time() // 90)) % 16
    if phase == 0:
        return Reading("error")
    if phase in (2, 6):
        return Reading("ok", "ok", "warning")
    if phase == 4:
        return Reading("ok", "ok")
    if phase == 8 and int(time.time() // 30) % 3 == 1:
        return Reading("ok", "warning")
    return Reading("ok", "ok", "ok")


ADAPTERS = {"Ping": ping, "TCP": tcp, "Demo": demo}


async def check(device):
    if device["maintenance"]:
        return Reading()
    try:
        return await asyncio.wait_for(ADAPTERS[device["adapter"]](device), 3)
    except asyncio.TimeoutError:
        if device["adapter"] == "Ping":
            return Reading("error")
        return Reading("unknown", "error")
    except OSError:
        return Reading("unknown", "error") if device["adapter"] == "TCP" else Reading()


def status(device, reading):
    if device["maintenance"]:
        return "maintenance"
    for value in ("error", "warning", "unknown"):
        if value in reading:
            return value
    return "ok"
