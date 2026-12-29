import re


def prepared_checks(name, kind):
    """Only known template roles. A check without its endpoint remains inactive."""
    if kind == "Rechner" and name == "MacBook Licht":
        return ["Ping"]
    if kind == "Lokale Anwendung" and name == "grandMA3 onPC":
        return ["Agent · grandMA3"]
    if kind == "USB-Gerät" and name == "grandMA3 DMX-Key":
        return ["Agent · DMX-Key"]
    if kind == "Netzwerkgerät":
        if re.match(r"^(?:Sennheiser )?(?:SR |ew )?IEM G4\b", name, re.I):
            return ["Sennheiser SR IEM G4"]
        if re.fullmatch(r"(?:Shure )?QLX-?D4(?: [0-9]+)?", name, re.I):
            return ["Shure QLXD4"]
        if re.fullmatch(r"(?:Netgear (?:AV )?)?M4250(?:-10G2F-PoE[+])?(?: [0-9]+)?", name, re.I):
            return ["M4250", "Ping"]
    return []
