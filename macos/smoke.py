"""Exercise the actual arm64 bundle without touching an existing installation."""

import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import urllib.request


def main(server):
    with tempfile.TemporaryDirectory() as work:
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            reservation.listen(1)
            env = {
                "PATH": "/usr/bin:/bin",
                "HOME": work,
                "STAGEWATCH_SUPPORT": work,
                "STAGEWATCH_LOG_DIR": work,
                "STAGEWATCH_ADDRESS": "127.0.0.1",
                "STAGEWATCH_PORT": str(port),
                "STAGEWATCH_PARENT": str(os.getpid()),
            }

            def expect(code, **changes):
                result = subprocess.run(
                    [server], env={**env, **changes}, cwd=work, timeout=30
                )
                assert result.returncode == code, (result.returncode, code)

            expect(74)  # port in use
            expect(72, STAGEWATCH_ADDRESS="0.0.0.0")
            expect(76, STAGEWATCH_ADDRESS="192.0.2.1")  # no TLS

        browser = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(2):
            process = subprocess.Popen(
                [server], env=env, cwd=work, stdout=subprocess.PIPE
            )
            try:
                assert select.select([process.stdout], [], [], 30)[
                    0
                ], "Kein Startsignal"
                line = process.stdout.readline()
                assert line, "Server vor Startsignal beendet"
                status = json.loads(line)
                assert status["ok"] and not status["lan"]
                assert isinstance(status["show"], bool)
                assert isinstance(status["incidents"], int)
                url = f"http://127.0.0.1:{port}/"
                with browser.open(url, timeout=5) as response:
                    assert response.status == 200 and b"StageWatch" in response.read()
                assert (Path(work) / "stagewatch.sqlite").is_file()
                expect(75)  # second process, same database
            finally:
                process.terminate()
                try:
                    process.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    raise
            assert process.returncode in (0, -15), process.returncode
    print(
        "Pakettest bestanden: Portkonflikt, LAN-Sperre, Start, Dashboard, Instanzschutz, Neustart"
    )


if __name__ == "__main__":
    main(str(Path(sys.argv[1]).resolve()))
