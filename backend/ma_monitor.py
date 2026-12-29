"""Strict, non-executable MA event vocabulary. No terminal text enters the API."""
import asyncio
import json
import os
import re
from contextlib import suppress

STAMP = r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d "
FIELDS = {
    "session": r"[\w .()\-]{1,64}",
    "login": "in|out",
    "parameters": r"[0-9]{1,7}",
    "key": "starter|connected|disconnected",
    "show": "No show|Show loading|Show loaded|Show saving",
    "jump": r"[0-9]{1,3} [0-9]{1,6}",
    "lua": "error",
    "network": "error",
    "loss": "lost",
}


def decode(raw):
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.get("monitor") not in ("waiting", "missing", "received", "off"):
        return None
    if data["monitor"] != "received" and len(data) != 1:
        return None
    for key, value in data.items():
        if key == "monitor":
            continue
        if key not in FIELDS or not isinstance(value, str) or not re.fullmatch(
            STAMP + "(?:" + FIELDS[key] + ")", value
        ):
            return None
    return data


# Only the desktop build provides this signed, single-purpose reader.
tasks = {}
history = {}
closing = set()


async def follow(key):
    proc = None
    try:
        proc = await asyncio.create_subprocess_exec(
            os.environ["STAGEWATCH_MA_HELPER"], key[-1],
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=2048,
        )
        async for line in proc.stdout:
            event = decode(line)
            if event and tasks.get(key) is asyncio.current_task():
                history[key] = event
    except (OSError, ValueError, KeyError):
        pass
    finally:
        if tasks.get(key) is asyncio.current_task():
            history[key] = {"monitor": "missing"}
        if proc:
            proc.stdin.close()
            try:
                await asyncio.wait_for(proc.wait(), 4)
            except TimeoutError:
                with suppress(ProcessLookupError):
                    proc.terminate()
                await proc.wait()


def stop(key):
    history.pop(key, None)
    task = tasks.pop(key, None)
    if task:
        closing.add(task)
        task.add_done_callback(closing.discard)
        task.cancel()


def reconcile(items):
    wanted = {(d["production"], d["id"], d["host"]) for d in items
              if not d.get("maintenance") and "Agent · grandMA3" in d["checks"]
              and d.get("options", {}).get("maSysmon") == "1"
              and "Demo" not in d["checks"]}
    for key in tasks.keys() - wanted:
        stop(key)


async def shutdown():
    reconcile([])
    await asyncio.gather(*closing, return_exceptions=True)


def diagnostic(d, host, running, agent_data):
    key = d["production"], d["id"], host
    if not running or agent_data is not None or d["options"].get("maSysmon") != "1":
        stop(key)
        return dict(sysmon=agent_data, sysmonVia="Agent") if running and agent_data else {}
    if key not in tasks and os.getenv("STAGEWATCH_MA_HELPER") and len(tasks) < 4:
        tasks[key] = asyncio.create_task(follow(key))
    return dict(sysmon=history.get(key, {"monitor": "waiting" if key in tasks else "missing"}),
                sysmonVia="StageWatch")
