"""Run AppKit/WKWebView against a disposable StageWatchServer on Apple Silicon."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "server", nargs="?", type=Path, help="StageWatchServer im Bundle"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "dist/native")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        probe = temp / "StageWatchDesktopProbe"
        subprocess.run(
            [
                "swiftc",
                "-target",
                "arm64-apple-macos13.0",
                "-module-cache-path",
                temp / "modules",
                ROOT / "macos/DesktopWindows.swift",
                ROOT / "bench/native.swift",
                "-o",
                probe,
            ],
            check=True,
            timeout=180,
        )
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            assert port != 8765
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": work,
            "CFFIXED_USER_HOME": work,
            "STAGEWATCH_SUPPORT": work,
            "STAGEWATCH_LOG_DIR": work,
            "STAGEWATCH_ADDRESS": "127.0.0.1",
            "STAGEWATCH_PORT": str(port),
            "STAGEWATCH_PARENT": str(os.getpid()),
        }
        if args.server:
            command = [args.server.resolve(strict=True)]
        else:
            env["PYTHONPATH"] = str(ROOT)
            command = [sys.executable, "-m", "macos.server"]

        @contextlib.contextmanager
        def server():
            child = subprocess.Popen(command, env=env, cwd=work, stdout=subprocess.PIPE)
            try:
                assert select.select([child.stdout], [], [], 40)[0], "Kein Startsignal"
                status = json.loads(child.stdout.readline())
                assert status["ok"] and not status["lan"]
                assert (temp / "stagewatch.sqlite").is_file()
                yield child
            finally:
                child.terminate()
                try:
                    child.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                    raise
                child.stdout.close()
            assert child.returncode in (0, -15)

        with contextlib.ExitStack() as stack:
            running = stack.enter_context(server())
            result = subprocess.Popen(
                [probe, f"http://127.0.0.1:{port}", args.out.resolve()],
                env=env,
                cwd=work,
            )
            try:
                until = time.monotonic() + 180
                while result.poll() is None:
                    if time.monotonic() > until:
                        raise TimeoutError("WKWebView-Selbsttest")
                    if running is not None and running.poll() is not None:
                        raise RuntimeError("Testserver unerwartet beendet")
                    if (temp / "stop.request").exists() and running is not None:
                        stack.close()
                        running = None
                        (temp / "stop.request").unlink()
                        (temp / "stopped").touch()
                    if (temp / "start.request").exists() and running is None:
                        running = stack.enter_context(server())
                        (temp / "start.request").unlink()
                        (temp / "started").touch()
                    time.sleep(0.1)
                if result.returncode:
                    raise SystemExit(result.returncode)
            finally:
                if result.poll() is None:
                    result.kill()
                    result.wait()


if __name__ == "__main__":
    main()
