import type { Device } from "./main";

export type Frame = {
  id: number;
  name: string;
  metrics: Record<string, unknown>;
};

// Use the receiver's last packet, never a browser cache or extrapolated frame.
export function lastTimecode(frames: Frame[], tracks: Device[], now: number) {
  let latest: { frame: Frame; received: number; loss: boolean } | undefined;
  for (const frame of frames) {
    const m = frame.metrics;
    if (
      m.lost !== true ||
      !m.timecode ||
      typeof m.received !== "number" ||
      !Number.isFinite(m.received) ||
      m.received > now + 2 ||
      (latest && latest.received >= m.received)
    )
      continue;
    const d = tracks.find(
      (x) => x.id === frame.id && x.checks.includes(frame.name),
    );
    if (!d || d.maintenance || d.stale) continue;
    latest = {
      frame,
      received: m.received,
      loss: d.timecodeLabel === "Signalverlust",
    };
  }
  if (!latest) return;
  const source = latest.frame.name === "ArtTimeCode" ? "Art-Net" : "MTC";
  return {
    frame: latest.frame,
    value: String(latest.frame.metrics.timecode),
    detail:
      source + " · Letzter Stand" + (latest.loss ? " · Signalverlust" : ""),
    level: latest.loss ? "error" : "unknown",
  };
}
