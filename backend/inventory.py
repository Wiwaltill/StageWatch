from .check_defaults import prepared_checks
from typing import Optional, Literal
from ipaddress import IPv4Address
from .schema import VERSION
from .extensions import ADAPTERS
from pydantic import BaseModel, ConfigDict, Field, model_validator

KINDS = [
    "Netzwerkgerät",
    "Rechner",
    "Lokale Anwendung",
    "USB-Gerät",
    "Companion-Verbindung",
    "Companion-Oberfläche",
    "Netzwerkstream",
    "Timecode-Signal",
    "Anwendungsclient",
]
CHECKS = [
    "Mac-Prozess",
    "Ping",
    "TCP",
    "Companion",
    "Modul",
    "Sony",
    "Hisense",
    "Oberfläche",
    "Show-Timer",
    "Timer-Client",
    "Demo",
    *ADAPTERS,
]


class Production(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=80)


class Network(Production):
    vlan: Optional[int] = Field(None, ge=1, le=4094)
    interface: str = ""
    local_ip: Optional[IPv4Address] = None
    routed: bool = False
    anchor: Optional[int] = None


class Settings(BaseModel):
    companion: Optional[IPv4Address] = None
    companion_port: Optional[int] = Field(None, ge=1, le=65535)
    timer_port: Optional[int] = Field(None, ge=1, le=65535)
    networks: list[Network] = []
    layout: dict[str, list[float]] = {}


class Device(Production):
    production: int
    trade: str = Field(min_length=1, max_length=50)
    location: str = Field(default="Offen", min_length=1, max_length=50)
    kind: str = KINDS[0]
    host: Optional[IPv4Address] = None
    port: int = Field(default=443, ge=1, le=65535)
    checks: list[str] = []
    dependencies: list[int] = []
    maintenance: bool = False
    alerts: Literal["all", "error", "off"] = "all"
    segment: str = ""
    switch: Optional[int] = None
    switch_port: str = ""
    source: Optional[int] = None
    instance: str = Field("", max_length=100)
    variables: dict[str, str] = Field(default_factory=dict, max_length=32)
    expected: str = ""
    profile: str = ""
    options: dict[str, str] = Field(default_factory=dict, max_length=64)

    @model_validator(mode="before")
    @classmethod
    def legacy(cls, data):
        data = dict(data)
        if "adapter" in data:
            data["checks"] = [data.pop("adapter")]
        if "dependency" in data:
            dep = data.pop("dependency")
            data["dependencies"] = [dep] if dep else []
        return data


def parents(d):
    return set(
        d["dependencies"] + [x for x in [d["switch"], d["source"]] if x is not None]
    )


def migrate(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > VERSION:
        raise RuntimeError("Neuere StageWatch-Datenbank")
    if version < 2:
        with db:
            db.execute("BEGIN")
            db.execute(
                "ALTER TABLE productions ADD COLUMN settings TEXT NOT NULL DEFAULT '{}'"
            )
            for row in db.execute("SELECT id,config FROM devices").fetchall():
                d = Device.model_validate_json(row["config"])
                db.execute(
                    "UPDATE devices SET config=? WHERE id=?",
                    (d.model_dump_json(), row["id"]),
                )
            db.execute("PRAGMA user_version=2")


def carnival(db, pid):
    def add(name, kind=0, deps=(), checks=(), profile=""):
        d = Device(
            name=name,
            production=pid,
            trade=trade,
            kind=KINDS[kind],
            dependencies=list(deps),
            checks=list(checks) or prepared_checks(name, KINDS[kind]),
            profile=profile,
        )
        return db.execute(
            "INSERT INTO devices(config) VALUES(?)", (d.model_dump_json(),)
        ).lastrowid

    trade = "Licht"
    light = add("MacBook Licht", 1)
    add("grandMA3 onPC", 2, [light])
    add("grandMA3 DMX-Key", 3, [light])
    trade = "Show-Control"
    mac = add("Haupt-MacBook", 1)
    qlab = add("QLab", 2, [mac])
    companion = add("Bitfocus Companion", 2, [mac], ["Companion"])
    converter = add("Super Timecode Converter", 2, [mac])
    add("Wireless Workbench", 2, [mac])
    timer = add("Show-Timer", 2, [mac], ["Show-Timer"])
    multi = add("Multiview", 2, [mac])
    trade = "Netzwerk"
    add("Swissonic Stage Router 2 MKII")
    for n in (1, 2):
        add(f"Netgear AV M4250-10G2F-PoE+ {n}")
    trade = "Video"
    for name in [
        "Magewell Pro Convert NDI to HDMI 1",
        "Magewell Pro Convert NDI to HDMI 2",
        "Magewell Pro Convert NDI to SDI",
        "BirdDog PLAY 1",
        "BirdDog PLAY 2",
    ]:
        add(name, profile="Decoder")
    for n in (1, 2):
        add(f"Sony Alpha 7 IV {n}", 4, [companion], ["Sony"], "Sony")
    add("Blackmagic ATEM 2 M/E Constellation HD")
    add("Blackmagic ATEM SDI Pro ISO")
    add("Hisense Smart TV FOH", 4, [companion], ["Hisense"], "Hisense")
    trade = "Audio"
    add("Midas M32R Live")
    for n in range(1, 7):
        add(f"Shure QLXD4 {n}")
    trade = "Bedienoberflächen"
    add("Stream Deck MK1 · USB", 3, [mac, companion], ["Oberfläche"])
    for n, name in enumerate(["MK2", "MK2 Scissor Keys", "XL"], 1):
        dock = add(f"Elgato Network Dock {n}")
        add("Stream Deck " + name, 5, [dock, companion], ["Oberfläche"])
    trade = "Show-Timer-Clients"
    for name in ["iPad 1", "iPad 2", "iPad 3", "Apple TV"]:
        add(name, 8, [timer], ["Timer-Client"])
    trade = "Virtuelle Signalquellen"
    for n in (1, 2):
        add(f"NDI · QLab {n}", 6, [qlab])
    add("NDI · NDI-Multiview", 6, [multi])
    add("MIDI-Timecode · QLab", 7, [qlab])
    add("Art-Net-Timecode · Super Timecode Converter", 7, [converter])
