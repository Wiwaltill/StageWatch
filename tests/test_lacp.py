import sqlite3

from backend import lacp

HEALTHY = """bond mode: lacp
bond key: 0x0001 interfaces: en7 (selected) en33 (selected)
bond interface: en7 priority: 0x8000 state: 0x3d partner system: test state: 0x3d
bond interface: en33 priority: 0x8000 state: 0x3d partner system: test state: 0x3d
"""


def test_lacp_selection_and_forwarding():
    assert lacp.evaluate(HEALTHY) is None
    warning = lacp.evaluate(HEALTHY.replace("en7 (selected)", "en7 (unselected)"))
    assert warning[0] == "warning" and "en7" in warning[1]
    assert lacp.evaluate(HEALTHY.replace("test state: 0x3d", "test state: 0x05", 1)) == warning
    assert "1/2" in lacp.evaluate(HEALTHY.replace(" en7 (selected)", ""))[1]
    assert lacp.evaluate(HEALTHY.replace("(selected)", "(unselected)")) == lacp.DOWN
    assert lacp.evaluate(HEALTHY.split("bond interface")[0]) == lacp.UNKNOWN
    assert lacp.evaluate("") == lacp.UNKNOWN


def test_lacp_incident_lifecycle():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE productions(id INTEGER PRIMARY KEY,demo INTEGER,mode TEXT);
        INSERT INTO productions VALUES (1,1,'active'),(2,0,'active'),(3,0,'paused');
        CREATE TABLE incidents(id INTEGER PRIMARY KEY,device INTEGER,production INTEGER,
            name TEXT,level TEXT,reason TEXT,start INTEGER,end INTEGER,closure TEXT,phase TEXT);
    """)
    targets = lacp.active_ids(db)
    warn = lacp.evaluate(HEALTHY.replace("en7 (selected)", "en7 (unselected)"))
    for t, finding in enumerate([warn, warn, lacp.DOWN, lacp.UNKNOWN, None, warn]):
        lacp.update(db, targets, finding, t)
    lacp.update(db, set(), None, 6)
    assert db.execute("SELECT production,level,start,end FROM incidents ORDER BY id").fetchall() == [
        (2, "warning", 0, 2), (2, "critical", 2, 4), (2, "warning", 5, 6)
    ]
