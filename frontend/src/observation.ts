import type { Device } from "./main";

// Only adapters with explicit module/device communication qualify.
// Ping, TCP, timecode and NDI discovery have separate evidence rules.
const modules = ["Modul", "Sony", "Hisense"];
const connections = [
  "ATEM",
  "ATEM ISO",
  "Companion",
  "Show-Timer",
  "Timer-Client",
  "Oberfläche",
  "Shure QLXD4",
  "Midas M32R",
  "M4250",
  "QLab OSC",
  "grandMA3 OSC",
  "NDI-Multiview",
];

// A partial observation is a display hint, never a new operating state.
export function observation(d: Device, now: number) {
  if (d.status !== "unknown" || d.maintenance || d.stale || d.outage) return;
  const fresh = (check: string) => {
    const r = d.results[check];
    return r && r.stamp <= now && now - r.stamp <= 30 ? r : undefined;
  };
  const decoder = fresh("BirdDog") || fresh("Magewell");
  if (decoder && d.options?.decoderVia !== "companion")
    return decoder.communication === "ok" ? "Online" : undefined;
  if (fresh("NDI-Quelle")?.metrics.announced === true) return "Online";
  if (fresh("Mac-Prozess")?.metrics.Prozess === "läuft") return "Läuft";
  const connected = (key: string) => fresh(key)?.communication === "ok";
  if (
    modules.some(connected) ||
    (d.options?.decoderVia === "companion" && decoder?.communication === "ok")
  )
    return "Modul verbunden";
  if (connections.some(connected)) return "Verbunden";
  if (fresh("TCP")?.communication === "ok") return "TCP erreichbar";
  if (fresh("Ping")?.network === "ok") return "Erreichbar";
}

export function failureDetail(d: Device, now: number) {
  const decoder = d.results.BirdDog || d.results.Magewell;
  if (
    decoder &&
    d.options?.decoderVia !== "companion" &&
    d.status === "error" &&
    !d.stale &&
    !d.maintenance &&
    decoder.communication === "error" &&
    decoder.network !== "ok" &&
    d.results.Ping?.network === "error" &&
    [decoder, d.results.Ping].every(
      (r) => r.stamp <= now && now - r.stamp <= 30,
    )
  )
    return "Offline";
  const ndi = d.results["NDI-Quelle"];
  const surface = d.results["Oberfläche"];
  const display = d.results["Timer-Client"];
  if (
    d.status === "error" &&
    !d.stale &&
    !d.maintenance &&
    ((ndi?.metrics.announced === false &&
      ndi.stamp <= now &&
      now - ndi.stamp <= 30) ||
      (display?.metrics.online === false &&
        display.stamp <= now &&
        now - display.stamp <= 30) ||
      (surface?.metrics.isConnected === false &&
        surface.stamp <= now &&
        now - surface.stamp <= 30))
  )
    return "Offline";
  const ping = d.results.Ping;
  if (
    d.status === "error" &&
    !d.stale &&
    !d.maintenance &&
    d.checks.length === 1 &&
    ping?.network === "error" &&
    ping.stamp <= now &&
    now - ping.stamp <= 30
  )
    return "Keine Ping-Antwort";
}

export function badgeStatus(d: Device) {
  if (d.status !== "unknown" || !d.observation) return d.status;
  return ["Online", "Modul verbunden", "Verbunden"].includes(d.observation)
    ? "ok"
    : "observed";
}

// Group live observations for the FOH counter without changing device health.
export function dashboardCategory(
  d: Device,
  status: Device["status"],
  active: boolean,
) {
  if (
    active &&
    status === "unknown" &&
    !d.maintenance &&
    !d.stale &&
    !d.outage &&
    ((d.observation === "Erreichbar" &&
      d.kind === "Netzwerkgerät" &&
      /^Swissonic Stage Router\b/i.test(d.name) &&
      d.checks.length === 1 &&
      d.checks[0] === "Ping") ||
      d.observation === "Online" ||
      d.observation === "Läuft" ||
      d.observation === "Modul verbunden" ||
      d.observation === "Verbunden" ||
      d.timecodeLabel === "Läuft")
  )
    return "ok";
  return status;
}
