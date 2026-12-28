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
