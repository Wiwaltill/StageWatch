"""Run the native lifecycle with disposable data from a previous bundled server."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import secrets
import select
import socket
import sqlite3
import subprocess
import tempfile
import time

import httpx
import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=Path)
    parser.add_argument("--previous", type=Path)
    opts = parser.parse_args()
    server = opts.server.resolve(strict=True)
    old = (opts.previous or server).resolve(strict=True)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build = root / "StageWatchLifecycleTest"
        sources = [
            Path("macos") / (name + ".swift")
            for name in [
                "ShowWake",
                "Launcher",
                "Menu",
                "Preferences",
                "Status",
                "DesktopWindows",
                "Alarm",
            ]
        ]
        subprocess.run(
            [
                "swiftc",
                "-D",
                "LAUNCHER_TEST",
                "-target",
                "arm64-apple-macos13.0",
                "-module-cache-path",
                os.getenv("CLANG_MODULE_CACHE_PATH", str(root / "modules")),
                *sources,
                "bench/LauncherTest.swift",
                "-o",
                build,
            ],
            check=True,
            timeout=180,
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        assert port != 8765
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": work,
            "CFFIXED_USER_HOME": work,
            "STAGEWATCH_SUPPORT": work,
            "STAGEWATCH_LOG_DIR": work,
            "STAGEWATCH_PORT": str(port),
            "STAGEWATCH_PARENT": str(os.getpid()),
        }
        settings = root / "launcher.json"
        settings.write_text(
            json.dumps(dict(host="127.0.0.1", port=port, cert="", key=""))
        )
        before = settings.read_bytes()
        credentials = {"name": "migration", "password": secrets.token_urlsafe(24)}
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=6
        ) as client:
            with subprocess.Popen(
                [old], cwd=root, env=env, stdout=subprocess.PIPE
            ) as previous:
                try:
                    assert select.select([previous.stdout], [], [], 40)[0]
                    assert json.loads(previous.stdout.readline())["ok"]
                    assert client.get("/api/session").json()["setup"]
                    client.post("/api/setup", json=credentials).raise_for_status()
                    response = client.post(
                        "/api/productions?template=karneval",
                        json={"name": "Update-Test"},
                    )
                    response.raise_for_status()
                    pid = response.json()
                finally:
                    previous.terminate()
                    previous.wait(20)
            db = root / "stagewatch.sqlite"

            def persisted():
                with contextlib.closing(
                    sqlite3.connect(f"file:{db}?mode=ro", uri=True)
                ) as con:
                    assert con.execute("pragma integrity_check").fetchone() == ("ok",)
                    assert con.execute(
                        "select name,mode from productions where id=?", (pid,)
                    ).fetchone() == ("Update-Test", "draft")
                    data = con.execute(
                        "select id,config from devices where json_extract(config,'$.production')=? order by id",
                        (pid,),
                    ).fetchall()
                    assert len(data) == 46
                    return data

            expected = persisted()
            with subprocess.Popen([build, server, work], cwd=root, env=env) as launcher:
                try:
                    deadline = time.monotonic() + 80

                    def wait(condition):
                        while not condition():
                            assert (
                                time.monotonic() < deadline and launcher.poll() is None
                            )
                            time.sleep(0.15)

                    wait(lambda: (root / "ready").exists())

                    def verify():
                        try:
                            return (
                                client.post("/api/login", json=credentials).status_code
                                == 200
                            )
                        except httpx.TransportError:
                            return False

                    wait(verify)

                    def children():
                        return [
                            child
                            for child in psutil.Process(launcher.pid).children()
                            if child.name() == "StageWatchServer"
                            and Path(child.exe()).resolve() == server
                        ]

                    owned = children()
                    assert len(owned) == 1
                    # Terminate only this test's known child. The launcher must recover.
                    owned[0].kill()
                    wait(
                        lambda: len(children()) == 1
                        and children()[0].pid != owned[0].pid
                    )
                    wait(verify)
                    active = children()[0]
                    (root / "shutdown").touch()
                    assert launcher.wait(35) == 0
                    assert not active.is_running()
                finally:
                    if launcher.poll() is None:
                        launcher.terminate()
                        launcher.wait(10)
            assert settings.read_bytes() == before
            assert expected == persisted()
            print(
                "Upgrade und App-Lebenszyklus bestanden: Konto, 46 Geräte im Entwurf, Menü, Fensterwechsel, Backend-Absturz, automatischer Wiederanlauf und kontrolliertes Beenden."
            )


if __name__ == "__main__":
    main()
