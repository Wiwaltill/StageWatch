from contextlib import asynccontextmanager
import sqlite3

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

from backend import widgets
from backend.main import initialize


@pytest.fixture
def app(tmp_path):
    @asynccontextmanager
    async def lifespan(app):
        db = sqlite3.connect(tmp_path / "widgets.sqlite")
        initialize(db)
        with db:
            db.execute(
                "INSERT OR IGNORE INTO productions(id,name) VALUES(2,'Weitere Produktion')"
            )
        app.state.db = db
        try:
            yield
        finally:
            db.close()

    api = FastAPI(lifespan=lifespan)

    @api.middleware("http")
    async def role(request, next_handler):
        request.state.name = "test"
        request.state.role = api.state.role
        return await next_handler(request)

    api.state.role = "admin"
    widgets.install(api)
    return api


url = "/api/widgets/1"


def test_changes_persist_and_conflict(app):
    with TestClient(app) as c:
        config = c.get(url).json()
        assert config["settings"] == widgets.Settings().model_dump()
        kinds = [
            dict(
                kind=k,
                target={"Gewerk": "Licht", "Gerät": "1", "Messwert": "2:battery"}.get(
                    k, ""
                ),
                size=2,
            )
            for k in widgets.KINDS
        ]
        config["settings"]["layouts"].append(dict(name="FOH", widgets=kinds))
        config["settings"]["active"] = "FOH"
        saved = c.post(url, json=config)
        assert saved.is_success
        assert c.post(url, json=config).status_code == 409
        assert c.get("/api/widgets/2").json()["settings"]["active"] == "Standard"
    with TestClient(app) as c:
        current = c.get(url).json()
        assert current == saved.json()
        assert current["settings"]["layouts"][1]["widgets"] == kinds
        current["settings"]["layouts"][1]["widgets"] = list(reversed(kinds))[1:]
        assert c.post(url, json=current).is_success


def test_lock_requires_separate_unlock(app):
    with TestClient(app) as c:
        data = c.get(url).json()
        data["settings"]["locked"] = True
        data = c.post(url, json=data).json()
        assert data["settings"]["locked"]
        data["settings"]["locked"] = False
        items = data["settings"]["layouts"][0]["widgets"]
        items.append({"kind": "Recording"})
        assert c.post(url, json=data).status_code == 423
        items.clear()
        assert c.post(url, json=data).is_success
        app.state.role = "operator"
        assert c.post(url, json=c.get(url).json()).status_code == 403


def test_isolated_device_references(app):
    with TestClient(app) as c:
        assert c.get("/api/widgets/999").status_code == 404
        other = "/api/widgets/2"
        copy = c.get(other).json()
        for kind, ref in (("Gerät", "1"), ("Messwert", "1:battery")):
            copy["settings"]["layouts"][0]["widgets"] = [dict(kind=kind, target=ref)]
            assert c.post(other, json=copy).status_code == 400


@pytest.mark.parametrize(
    "layout",
    [
        dict(active="falsch"),
        dict(layouts=[dict(name="Standard"), dict(name="standard")]),
        dict(layouts=[dict(widgets=[dict(kind="CPU", size=5)])]),
        dict(layouts=[dict(widgets=[dict(kind="CPU", target="1")])]),
        dict(layouts=[dict(widgets=[dict(kind="Gerät", target="-1")])]),
        dict(layouts=[dict(widgets=[dict(kind="Messwert", target="10:")])]),
        dict(layouts=[dict(widgets=[dict(kind="Gewerk", target="")])]),
        dict(layouts=[dict(widgets=[dict(kind="falsch")])]),
        dict(layouts=[dict(widgets=[dict(kind="CPU")] * 49)]),
        dict(locked="false"),
    ],
)
def test_invalid_dashboard(layout):
    with pytest.raises(ValidationError):
        widgets.Settings.model_validate(layout)
