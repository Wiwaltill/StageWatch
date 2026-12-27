from tests.client import TestClient
from backend.main import app
from backend.backups import save, available
import sqlite3


def test_safe_restore(tmp_path, monkeypatch):
    path = tmp_path / "test.sqlite"
    monkeypatch.setenv("STAGEWATCH_DB", str(path))
    with TestClient(app) as c:
        base = "/api/backups"
        assert c.post(base + "/policy", json={"hours": 0, "keep": 1}).is_success
        assert c.post(base + "/policy", json={"hours": 1, "keep": 0}).status_code == 422
        name = c.post(base).json()
        link = base + "/" + name
        assert c.post(link + "/check").is_success
        c.post("/api/productions", json={"name": "Neu"}).raise_for_status()
        assert c.post(link + "/restore", json={"confirm": name}).status_code == 400
        broken = app.state.store / "manual-1.sqlite"
        broken.write_bytes(b"defekt")
        assert c.post(base + "/manual-1.sqlite/check").status_code == 409
        assert (
            c.post(
                base + "/manual-1.sqlite/restore",
                json={"confirm": broken.name, "replace": True},
            ).status_code
            == 409
        )
        save(app.state, "auto")
        save(app.state, "auto")
        assert len(available(app.state.store)) == 3
        r = c.post(link + "/restore", json={"confirm": name, "replace": True})
        assert c.get(base).status_code == 401
        for file, count in [(path, 1), (app.state.store / r.json()["safety"], 2)]:
            db = sqlite3.connect(file)
            assert db.execute("SELECT count(*) FROM productions").fetchone()[0] == count
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            db.close()
