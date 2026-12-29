import base64
from pathlib import Path
from xml.etree import ElementTree


def test_grandma3_self_contained_plugin():
    folder = Path(__file__).resolve().parents[1] / "docs" / "grandma3"
    root = ElementTree.parse(folder / "StageWatch.xml").getroot()
    assert root.tag == "GMA3" and root.get("DataVersion") == "2.5.1.1"
    plugin, = root.findall("UserPlugin")
    assert plugin.get("Name") == "StageWatch"
    component, = plugin.findall("ComponentLua")
    assert not component.get("FileName")
    content, = component.findall("FileContent")
    assert content.get("Size") == "1"
    block, = content.findall("Block")
    code = base64.b64decode(block.attrib["Base64"], validate=True)
    assert code == (folder / "StageWatch.lua").read_bytes()
    assert b"/stagewatch/ma3,s," in code
