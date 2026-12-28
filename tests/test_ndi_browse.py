from backend import ndi
from backend.inventory import Device


def test_metadata_only_distinct_targets():
    line = r"MAC\.LOCAL\032(NDI\032TV)._ndi._tcp SRV 0 0 5962 mac.local."
    name = "MAC.LOCAL (NDI TV)"
    assert ndi.parse(line + "\n" + line) == [name]
    assert not ndi.parse(line + "\n" + line.replace("5962", "5963"))
    d = Device(production=2, name="NDI · NDI TV", trade="Video", kind="Netzwerkstream").model_dump()
    report = dict(notes=[], rows=[dict(id=1)])
    changes = {}
    ndi.assign({1:d, 2:d}, [name], changes, report)
    assert not changes
    ndi.assign({1:d}, [name], changes, report)
    assert changes[1].options["ndiName"] == name
    assert changes[1].checks == ["NDI-Quelle"]
    assert not d["options"]


def test_presence_without_media(monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from backend.telemetry import summarize

    async def check(names):
        async def browse(*, presence):
            assert presence
            return names
        monkeypatch.setattr(ndi, "browse", browse)
        result = await ndi.observe(SimpleNamespace(cache={}), "QLab")
        d = Device(production=2, name="QLab", trade="Video", kind="Netzwerkstream",
                   checks=[ndi.CHECK]).model_dump()
        state = summarize(d, {ndi.CHECK: result}, result["stamp"])
        assert state["signal"] == state["operation"] == "unknown"
        return result, state

    online, _ = asyncio.run(check({"QLab"}))
    assert online["metrics"]["announced"] and "Hinweis" not in online["metrics"]
    offline, state = asyncio.run(check(set()))
    assert not offline["metrics"]["announced"] and state["status"] == "error"
    failed, state = asyncio.run(check(None))
    assert "announced" not in failed["metrics"] and state["status"] == "unknown"
