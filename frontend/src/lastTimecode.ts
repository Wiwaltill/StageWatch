import type { Device } from "./main";

export type Frame = {
  id: number;
  name: string;
  metrics: Record<string, unknown>;
  difference?: { id: number; name: string; frames: number };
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

// Fixed sign convention regardless of which receiver was registered first.
export function frameOffset(
  selected: Pick<Frame, "id" | "name"> | undefined,
  frames: Frame[],
  tracks: Device[],
) {
  if (!selected) return;
  const group = tracks
    .find((d) => d.id === selected.id)
    ?.options.tc_group?.trim();
  if (!group) return;
  const pair = frames.filter((f) =>
    tracks.some(
      (d) =>
        d.id === f.id &&
        d.checks.includes(f.name) &&
        d.options.tc_group?.trim() === group &&
        !d.maintenance &&
        !d.stale,
    ),
  );
  const mtc = pair.find((f) => f.name === "MIDI-Timecode");
  const art = pair.find((f) => f.name === "ArtTimeCode");
  if (pair.length !== 2 || !mtc || !art) return;
  const a = mtc.metrics,
    b = art.metrics;
  if (
    !a.timecode ||
    !b.timecode ||
    typeof a.rate !== "number" ||
    a.rate !== b.rate
  )
    return;
  const stopped = (m: Frame["metrics"]) =>
    m.lost === true || m.running === "false";
  const end = stopped(a) && stopped(b);
  let delta: number;
  if (end) {
    // Track.frames includes MTC quarter-frame latency compensation during playback.
    // The final comparison must match the two displayed timecodes.
    if (typeof a.frames !== "number" || typeof b.frames !== "number") return;
    delta =
      a.frames -
      Number(a.correction ?? 0) -
      b.frames +
      Number(b.correction ?? 0);
  } else {
    if (a.running !== "true" || b.running !== "true" || a.Hinweis || b.Hinweis)
      return;
    const relative = (x: Frame, y: Frame) =>
      x.difference?.id === y.id && x.difference.name === y.name
        ? x.difference.frames
        : undefined;
    delta = relative(mtc, art) ?? -(relative(art, mtc) ?? NaN);
  }
  if (!Number.isFinite(delta)) return;
  const value = (delta > 0 ? "+" : "") + String(delta).replace(".", ",");
  return {
    text: (end ? "Δ " : "Δ ≈ ") + value + " F",
    warn: Math.abs(delta) >= 1,
    title:
      (end ? "Letzte Frames" : "Laufende Schätzung") +
      " · MTC − Art-Net · Plus bedeutet MTC voraus · MTC " +
      a.timecode +
      " · Art-Net " +
      b.timecode,
  };
}
