import asyncio
from backend import timecode_setup as setup
from backend.inventory import Device


def test_only_unique_running_unassigned(monkeypatch):
    for kind in (setup.show.MTC, setup.show.ART):
        hit = dict(kind=kind, host="192.0.2.1", local="192.0.2.2", source="4",
                   label="Quelle", timecode="01:02:03:04")
        hits = [hit]
        async def fake(kinds):
            return hits, []
        monkeypatch.setattr(setup, "discover", fake)
        raw = Device(name=kind, production=1, trade="TC", kind="Timecode-Signal",
                     checks=[kind]).model_dump()
        def run(items):
            changes = {}
            asyncio.run(setup.assign(items, changes, dict(notes=[], rows=[dict(id=1)])))
            return changes
        assert not run({1:raw, 2:raw})
        assert not run({1:dict(raw, maintenance=True)})
        d = run({1:raw})[1]
        assert setup.show.configuration(kind, d.model_dump(mode="json"))[-1] == 4
        assert not run({1:d.model_dump()})
        hits.append(hit)
        assert not run({1:raw})
