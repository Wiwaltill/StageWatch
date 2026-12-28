import asyncio

import httpx

from backend import dock_links
from backend.inventory import Device


def surface(key, dock=False):
    return dict(id=key, type="Elgato Stream Deck " + ("Network Dock" if dock else "XL"),
                integrationType="elgato-stream-deck", isConnected=True)


def item(key, deps=()):
    return Device(name=key, trade="Test", production=1, instance=key, checks=["Oberfläche"],
                  dependencies=list(deps)).model_dump(mode="json")


def test_locations_only_read_connected_elgato(monkeypatch):
    client = httpx.AsyncClient
    calls = []

    def handle(req):
        assert req.method == "GET" and "authorization" not in req.headers
        calls.append(req.url.path)
        return httpx.Response(200, text="Local")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(
        transport=httpx.MockTransport(handle), **kw))
    rows = [surface("streamdeck:abc"), dict(surface("other"), isConnected=False),
            dict(surface("remote"), integrationType="satellite")]
    assert asyncio.run(dock_links.locations("http://localhost", rows)) == {"streamdeck:abc": "Local"}
    assert calls == ["/api/variable/internal/surface_streamdeck_abc_location/value"]


def test_rewire_only_unique_without_cycles():
    rows = [surface("xl"), surface("dock", True), surface("old", True)]
    items = {1: item("xl", [4, 3]), 2: item("dock"), 3: item("old"), 4: item("companion")}
    ip = "192.168.1.10"
    loc = dict(xl=ip, dock=ip, old="192.168.1.11")

    def links(values):
        return list(dock_links.links(items, rows, values))

    assert links(loc) == [(1, [4, 2])]
    assert links(dict(loc, xl="Local")) == [(1, [4])]
    assert not links(dict(loc, old=ip))
    assert not links({})
    items[2]["dependencies"] = [1]
    assert not links(loc)
    items[2]["dependencies"] = []
    items[2]["host"] = "192.168.1.12"
    assert not links(loc)
    rows[0]["isConnected"] = False
    assert not links(dict(loc, xl="Local"))
