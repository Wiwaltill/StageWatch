from fastapi.testclient import TestClient as Client
import secrets


class TestClient(Client):
    __test__ = False
    password = secrets.token_urlsafe(24)

    def __init__(self, app):
        super().__init__(app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))

    def __enter__(self):
        super().__enter__()
        route = "setup" if self.get("/api/session").json()["setup"] else "login"
        self.post(
            "/api/" + route, json=dict(name="test", password=self.password)
        ).raise_for_status()
        return self

    def websocket_connect(self, url, **kw):
        return super().websocket_connect("ws://127.0.0.1" + url, **kw)
