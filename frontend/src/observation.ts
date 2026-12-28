import type { Device } from "./main";

// A partial observation is a display hint, never a new operating state.
export function observation(d: Device, now: number, all: Device[] = []) {
  if (
    d.status === "unconfigured" &&
    !d.maintenance &&
    !d.outage &&
    !d.stale &&
    /^Elgato Network Dock\b/i.test(d.name)
  ) {
    const linked = all.filter(
      (x) =>
        x.production === d.production &&
        x.dependencies.includes(d.id) &&
        x.checks.includes("Oberfläche"),
    );
    if (linked.length === 1) {
      const deck = linked[0],
        r = deck.results["Oberfläche"];
      if (
        !deck.maintenance &&
        !deck.stale &&
        r?.communication === "ok" &&
        r.stamp <= now &&
        now - r.stamp <= 30
      )
        return "Deck verbunden";
    }
  }
  if (d.status !== "unknown" || d.maintenance || d.stale || d.outage) return;
  const fresh = (check: string) => {
    const r = d.results[check];
    return r && r.stamp <= now && now - r.stamp <= 30 ? r : undefined;
  };
  if (fresh("NDI-Quelle")?.metrics.announced === true) return "Angekündigt";
  if (fresh("Mac-Prozess")?.metrics.Prozess === "läuft") return "Läuft";
  if (fresh("Modul")?.communication === "ok") return "Modul verbunden";
  if (
    fresh("Oberfläche")?.communication === "ok" ||
    fresh("Timer-Client")?.communication === "ok"
  )
    return "Verbunden";
  if (fresh("TCP")?.communication === "ok") return "TCP erreichbar";
  if (fresh("Ping")?.network === "ok") return "Erreichbar";
}

export function failureDetail(d: Device, now: number) {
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
