import type { Device } from "./main";

// Only match known product names. Never infer an address or instance from a number.
const models: [RegExp, string][] = [
  [/^(?:elgato network dock|swissonic stage router)\b/i, "Ping"],
  [/^(?:sennheiser )?(?:sr |ew )?iem g4\b/i, "Sennheiser SR IEM G4"],
  [/^sony (?:alpha\b|[0-9]+$)/i, "Sony"],
  [/^hisense\b/i, "Hisense"],
  [/^(?:blackmagic )?atem\b.*\biso\b/i, "ATEM ISO"],
  [/^(?:blackmagic )?atem\b/i, "ATEM"],
  [/^birddog play\b/i, "BirdDog"],
  [/^magewell pro convert\b/i, "Magewell"],
  [/^(?:netgear (?:av )?)?m4250\b/i, "M4250"],
  [/^(?:shure )?qlx[- ]?d4\b/i, "Shure QLXD4"],
  [/^(?:midas )?m32r\b/i, "Midas M32R"],
  [/^(?:elgato )?stream deck\b/i, "Oberfläche"],
  [/^(?:bitfocus )?companion$/i, "Companion"],
  [/^show[- ]?timer$/i, "Show-Timer"],
  [/^midi[- ]timecode\b/i, "MIDI-Timecode"],
  [/^art[- ]?net[- ]timecode\b/i, "ArtTimeCode"],
  [
    /^(?:schallpegel schorsch|wireless workbench(?: [67])?|super ?timecode converter|qlab|(?:ndi[- ]?)?multiview)$/i,
    "Mac-Prozess",
  ],
];

export function suggestCheck(name: string, address: string, device?: Device) {
  if (device?.profile === "Sony" || device?.profile === "Hisense")
    return device.profile;
  const text = name.trim().replace(/\s+/g, " ");
  const match = models.find(([pattern]) => pattern.test(text));
  if (match) return match[1];
  if (/^(sony|hisense)\b/i.test(text)) return "";
  return address.trim() ? "Ping" : "";
}

export function defaultKind(checks: string[]) {
  if (checks.includes("Mac-Prozess")) return "Lokale Anwendung";
  if (checks.includes("Oberfläche")) return "Companion-Oberfläche";
  if (checks.includes("Timer-Client")) return "Anwendungsclient";
  if (
    checks.some((x) =>
      ["Sony", "Hisense", "Modul"].includes(x),
    )
  )
    return "Companion-Verbindung";
  if (checks.some((x) => ["MIDI-Timecode", "ArtTimeCode"].includes(x)))
    return "Timecode-Signal";
  return "Netzwerkgerät";
}
