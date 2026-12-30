"""One display decision for the FOH dashboard and native status pipe."""
import re

CONNECTIONS = (
    "Modul", "Sony", "Hisense", "ATEM", "ATEM ISO", "Companion", "Show-Timer",
    "Timer-Client", "Oberfläche", "Sennheiser SR IEM G4", "Shure QLXD4", "Midas M32R", "M4250",
    "QLab OSC", "grandMA3 OSC", "NDI-Multiview",
)


def dashboard_online(d, now):
    if d["maintenance"] or d["stale"]:
        return False

    def current(stamp):
        return stamp is not None and 0 <= now - stamp <= 30

    if d["status"] == "ok":
        return current(d.get("checked"))
    if d["status"] != "unknown" or d.get("outage"):
        return False
    if d.get("timecodeLabel") == "Läuft":
        return True

    def fresh(name):
        r = d["results"].get(name)
        return r if r and current(r["stamp"]) else {}

    decoder = fresh("BirdDog") or fresh("Magewell")
    if decoder and d.get("options", {}).get("decoderVia") != "companion":
        return decoder["communication"] == "ok"
    if (fresh("NDI-Quelle").get("metrics", {}).get("announced") is True
            or fresh("Mac-Prozess").get("metrics", {}).get("Prozess") == "läuft"
            or decoder.get("communication") == "ok"
            or any(fresh(k).get("communication") == "ok" for k in CONNECTIONS)):
        return True
    return (d["checks"] == ["Ping"] and d["kind"] == "Netzwerkgerät"
            and bool(re.match(r"Swissonic Stage Router\b", d["name"], re.I))
            and fresh("Ping").get("network") == "ok")
