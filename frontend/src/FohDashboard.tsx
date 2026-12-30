import { dashboardCategory } from "./observation";
import { frameOffset, lastTimecode, type Frame } from "./lastTimecode";
import { memo, useEffect, useId, useRef, useState } from "react";
import {
  ArrowDownWideNarrow,
  AudioLines,
  Cable,
  ChevronRight,
  CircleX,
  Clock3,
  Laptop,
  Layers,
  Lightbulb,
  Mic,
  MonitorPlay,
  Network,
  Router,
  Server,
  SlidersVertical,
  TriangleAlert,
  Video,
  Wifi,
} from "lucide-react";
import type { Device, EventRow, Production, State } from "./main";
import "./foh-dashboard.css";

type Props = {
  p: Production;
  ds: Device[];
  s: State;
  events: EventRow[];
  live: boolean;
  open: (device: Device) => void;
  go: (page: number) => void;
  minutes?: number;
  visible?: boolean;
};

const deviceNames = new Intl.Collator("de", {
  numeric: true,
  sensitivity: "base",
});

const cards = [
  { key: "ok", text: "Online", icon: Laptop },
  { key: "warning", text: "Warnungen", icon: TriangleAlert },
  { key: "error", text: "Fehler", icon: CircleX },
  { key: "total", text: "Gesamt", icon: Layers },
] as const;
type Filter = (typeof cards)[number]["key"];
const statusText = {
  ok: "Online",
  warning: "Warnung",
  error: "Fehler",
  critical: "Kritisch",
  maintenance: "Wartung",
  unknown: "Unbekannt",
  stale: "Veraltet",
  unconfigured: "Offen",
  info: "Information",
};

function iconFor(d: Device) {
  if (d.kind === "Rechner") return Laptop;
  if (d.kind === "Timecode-Signal") return Clock3;
  if (d.name.includes("QLab")) return MonitorPlay;
  if (/M32|Console|grandMA|Lichtpult/i.test(d.name)) return SlidersVertical;
  if (/Shure|QLXD/i.test(d.name)) return Mic;
  if (/Switch|M4250/i.test(d.name)) return Router;
  if (/Access Point|WLAN/i.test(d.name)) return Wifi;
  if (/Server|Rack/i.test(d.name)) return Server;
  if (d.trade === "Audio") return AudioLines;
  if (d.trade === "Video") return Video;
  if (d.trade === "Netzwerk") return Network;
  if (d.trade === "Licht") return Lightbulb;
  return Cable;
}

const current = (stamp: number | null, now: number, ttl = 30) =>
  stamp != null && stamp <= now && now - stamp <= ttl;

function technical(d: Device, active: boolean, now: number): Device["status"] {
  if (d.maintenance) return "maintenance";
  if (!active) return d.checked ? "stale" : "unknown";
  if (d.status === "critical") return "error";
  if (d.status === "ok" && (d.stale || !current(d.checked, now)))
    return "stale";
  return d.status;
}

function readout(d: Device, now: number, incident?: EventRow) {
  if (d.stale || d.maintenance) return "–";
  if (incident?.level === "critical") return incident.reason;
  for (const [source, r] of Object.entries(d.results)) {
    if (!current(r.stamp, now)) continue;
    const m = r.metrics;
    if (source === "Sennheiser SR IEM G4" && typeof m.frequencyMHz === "number")
      return m.rfMuted
        ? "HF stumm"
        : m.frequencyMHz.toFixed(3).replace(".", ",") + " MHz" + (m.mode ? " · " + m.mode : "");
    if (
      (source === "BirdDog" || source === "Magewell") &&
      d.options.decoderVia !== "companion"
    ) {
      if (d.ndiRoute) {
        const warning =
          Array.isArray(m.Meldungen) && m.Meldungen.length
            ? m.Meldungen[0]
            : undefined;
        return d.ndiRoute.name + " · " + (warning || d.ndiRoute.state);
      }
      if (Array.isArray(m.Meldungen) && m.Meldungen.length)
        return String(m.Meldungen[0]);
      if (m.Hinweis) return String(m.Hinweis);
      if (r.communication === "ok") return String(m.source || "Geräte-API");
    }
    if (source === "Mac-Prozess" && m.Prozess) return "Mac-Prozess";
    if (source === "Ping" && r.network === "ok") return "Ping";
    if (m.Hinweis) return String(m.Hinweis);
    if (r.communication !== "ok") continue;
    if (Array.isArray(m.linkLoss) && m.linkLoss.length)
      return "Port " + m.linkLoss.join(", ");
    if (Array.isArray(m.Meldungen) && m.Meldungen.length)
      return String(m.Meldungen[0]);
    if (source === "Sony" && m.connected !== "true") continue;
    if (typeof m.battery_bars === "number")
      return "Akku " + m.battery_bars + "/5";
    const battery = m.battery_percent ?? m.battery;
    if (/^\d{1,3}$/.test(String(battery)) && Number(battery) <= 100)
      return "Akku " + battery + " %";
    if (source === "Demo" || source === "Sony" || source === "ATEM ISO") {
      if (d.checks.includes("Sony") && d.checks.includes("ATEM ISO"))
        return "REC unklar";
      if (m.recording_pending === "true") return "REC angefragt";
      if (m.recording === "true") return "REC";
      if (m.recording === "false") return "REC inaktiv";
    }
    if (m.cue) return "Cue " + m.cue;
    if (m["Nächste Cue"]) return "Nächste Cue " + m["Nächste Cue"];
    if (m.program) return "PGM " + m.program;
    if (m.timecode) return String(m.timecode);
    if (m.fps) return String(m.fps) + " fps";
    if (Array.isArray(m.clients)) return m.clients.length + " Clients";
    if (m.source_name || m.source) return String(m.source_name || m.source);
  }
  return incident?.reason || "–";
}

function Inventory({
  ds,
  open,
  go,
  events,
  active,
  now,
}: Pick<Props, "ds" | "open" | "go" | "events"> & {
  active: boolean;
  now: number;
}) {
  const [filter, select] = useState<Filter>("total");
  const [priority, sort] = useState(() => localStorage.fohPriority !== "off");
  const scroller = useRef<HTMLDivElement>(null);
  const incidents = new Map<number, EventRow>();
  if (active) for (const e of events) if (!e.end) incidents.set(e.device, e);
  const counts = { ok: 0, warning: 0, error: 0, total: ds.length };
  const rows = ds
    .map((d) => {
      const status = technical(d, active, now);
      const category = dashboardCategory(d, status, active);
      if (category === "ok" || category === "warning" || category === "error")
        counts[category]++;
      const incident = incidents.get(d.id);
      const critical = incident?.level === "critical";
      const rank = critical
        ? 0
        : status === "error"
          ? 1
          : status === "warning"
            ? 2
            : 3;
      return { d, status, category, incident, critical, rank };
    })
    .filter((row) => filter === "total" || row.category === filter);
  rows.sort((a, b) => {
    if (priority && a.rank !== b.rank) return a.rank - b.rank;
    return deviceNames.compare(a.d.name, b.d.name);
  });
  const other = ds.length - counts.ok - counts.warning - counts.error;

  return (
    <>
      <div className="foh-cards">
        {cards.map(({ key, text, icon: Icon }) => (
          <button
            key={key}
            className={
              "foh-card " + (active || key === "total" ? key : "unknown")
            }
            aria-label={text}
            aria-description={
              active || key === "total"
                ? String(counts[key])
                : "Keine Live-Daten"
            }
            aria-pressed={filter === key}
            title={
              key === "total"
                ? "Alle Geräte · " +
                  other +
                  " ohne eindeutigen Befund oder in Wartung"
                : key === "ok"
                  ? "Online · einschließlich laufender Anwendungen und bestätigter Verbindungen"
                  : "Filtern · " + text
            }
            onClick={() => {
              select(filter === key ? "total" : key);
              if (scroller.current) scroller.current.scrollTop = 0;
            }}
          >
            <span>
              <Icon strokeWidth={1.8} />
            </span>
            <div>
              <strong>{active || key === "total" ? counts[key] : "–"}</strong>
              {text}
            </div>
          </button>
        ))}
      </div>
      <section className="foh-inventory" aria-label="Geräteübersicht">
        <div className="foh-heading">
          <h2>
            <button onClick={() => go(1)}>
              Geräteübersicht
              <ChevronRight />
            </button>
          </h2>
          <button
            className="foh-priority"
            aria-label="Kritische Geräte zuerst"
            title="Kritische Geräte zuerst"
            aria-pressed={priority}
            onClick={() => {
              localStorage.fohPriority = priority ? "off" : "on";
              sort(!priority);
              if (scroller.current) scroller.current.scrollTop = 0;
            }}
          >
            <ArrowDownWideNarrow />
          </button>
        </div>
        <div className="foh-table" role="table" aria-label="Gerätezustände">
          <div className="foh-columns" role="row">
            <span role="columnheader">Gerät</span>
            <span role="columnheader">Status</span>
            <span role="columnheader">Messwert</span>
          </div>
          <div ref={scroller} className="foh-scroll" role="rowgroup">
            {rows.map(({ d, status, category, incident, critical }) => {
              const Icon = iconFor(d);
              const partial =
                active && (status === "unknown" || status === "unconfigured")
                  ? d.observation
                  : undefined;
              const text =
                (active && status === d.status && d.timecodeLabel) ||
                partial ||
                (status === "error" && d.failureDetail) ||
                statusText[status];
              const reading = active ? readout(d, now, incident) : "–";
              return (
                <div
                  key={d.id}
                  role="row"
                  className="foh-row"
                  title={[d.name, text, reading, incident?.reason]
                    .filter(Boolean)
                    .join(" · ")}
                >
                  <span role="cell">
                    <button onClick={() => open(d)}>
                      <Icon strokeWidth={1.6} />
                      <span>{d.name}</span>
                    </button>
                  </span>
                  <span
                    role="cell"
                    className={
                      category === "ok" ? "ok" : partial ? "observed" : status
                    }
                  >
                    <i />
                    {text}
                    {critical && (
                      <TriangleAlert
                        className="error"
                        aria-label="Kritische Störung"
                      />
                    )}
                  </span>
                  <span role="cell">{reading}</span>
                </div>
              );
            })}
            {!rows.length && (
              <div className="foh-empty">
                {ds.length ? "Keine Treffer" : "Keine Geräte"}
              </div>
            )}
          </div>
        </div>
      </section>
    </>
  );
}

// Poll only cached server snapshots, without overlapping requests or polling
// hidden windows. Never reuse data across a production or source change.
function useSnapshot<T>(url: string | null, interval: number) {
  const [result, set] = useState<{ url: string; data: T }>();
  useEffect(() => {
    set(undefined);
    if (!url) return;
    let timer: number, request: AbortController | undefined;
    function stop() {
      window.clearTimeout(timer);
      request?.abort();
      request = undefined;
    }
    async function read() {
      if (document.hidden || !url) return;
      const controller = (request = new AbortController());
      const timeout = window.setTimeout(() => controller.abort(), interval * 2);
      try {
        const response = await fetch(url, {
          signal: controller.signal,
          cache: "no-store",
        });
        if (!response.ok) throw Error();
        const data = await response.json();
        if (request === controller) set({ url, data });
      } catch {
        if (request === controller) set(undefined);
      } finally {
        window.clearTimeout(timeout);
        if (request === controller) timer = window.setTimeout(read, interval);
      }
    }
    function refresh() {
      stop();
      set(undefined);
      void read();
    }
    document.addEventListener("visibilitychange", refresh);
    void read();
    return () => {
      stop();
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [url, interval]);
  return result?.url === url ? result.data : undefined;
}

function recording(d: Device, active: boolean, demo: boolean, now: number) {
  const sources = d.checks.filter((c) =>
    demo ? c === "Demo" : c === "ATEM ISO" || c === "Sony",
  );
  const r = sources.length === 1 ? d.results[sources[0]] : undefined;
  const sony = sources[0] === "Sony";
  if (d.maintenance) return { text: "Wartung" };
  if (
    !active ||
    d.stale ||
    !r ||
    !current(r.stamp, now) ||
    r.communication !== "ok" ||
    (sony && r.metrics.connected !== "true")
  )
    return { text: "Unbekannt" };
  const m = r.metrics;
  if (m.recording_pending === "true") return { text: "Wartet" };
  if (m.recording !== "true")
    return { text: m.recording === "false" ? "Inaktiv" : "Unbekannt" };
  const t = m.recording_time_seconds;
  if (!/^\d{1,9}$/.test(String(t))) return { on: true, text: "REC" };
  // Only the simulation follows the server pulse between adapter readings.
  // Live sources show their reported durations, never a browser stopwatch.
  const n = Number(t) + (demo ? now - r.stamp : 0);
  const duration = [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
  return { on: true, text: (sony ? "≈ " : "") + duration };
}

function Show({
  p,
  ds,
  now,
  active,
  go,
  open,
}: Pick<Props, "p" | "ds" | "go" | "open"> & { active: boolean; now: number }) {
  const recorders = ds.filter(
    (d) =>
      d.capabilities.includes("rec") ||
      d.checks.some((c) => c === "Sony" || c === "ATEM ISO") ||
      d.name === "Blackmagic ATEM SDI Pro ISO",
  );
  const tracks = ds.filter(
    (d) =>
      !d.maintenance &&
      !d.stale &&
      d.checks.some((c) => c === "ArtTimeCode" || c === "MIDI-Timecode"),
  );
  const frames = useSnapshot<Frame[]>(
    active && !p.demo && tracks.length ? "/api/show/timecode/" + p.id : null,
    500,
  );
  const signals = !active
    ? []
    : p.demo
      ? ds.flatMap((d) => {
          const r = d.results.Demo;
          return !d.stale &&
            !d.maintenance &&
            r?.communication === "ok" &&
            current(r.stamp, now) &&
            r.metrics.timecode
            ? [{ id: d.id, name: "Demo", metrics: r.metrics }]
            : [];
        })
      : (frames || []).filter(
          ({ id, name, metrics: m }) =>
            tracks.some((d) => d.id === id && d.checks.includes(name)) &&
            !m.Hinweis &&
            m.timecode &&
            typeof m.received === "number" &&
            now - m.received <= 1 &&
            m.received - now <= 2,
        );
  const frame = signals.find((f) => f.metrics.running === "true") || signals[0];
  const held =
    active && !p.demo && !frame
      ? lastTimecode(frames ?? [], tracks, now)
      : undefined;
  const offset = !p.demo
    ? frameOffset(frame ?? held?.frame, frames ?? [], tracks)
    : undefined;
  const m = frame?.metrics;
  const source = p.demo
    ? m?.source
    : frame?.name === "ArtTimeCode"
      ? "Art-Net"
      : "MIDI";
  const detail = m
    ? [
        source,
        m.fps ? String(m.fps).replace(".", ",") + " fps" : "Rate offen",
        m.drop ? "DF" : "",
        m.running === "true"
          ? "Läuft"
          : m.running === "false"
            ? "Stillstand"
            : "Empfang",
      ]
        .filter(Boolean)
        .join(" · ")
    : !active
      ? "Keine Live-Daten"
      : p.demo || tracks.length
        ? "Kein Empfang"
        : "Keine aktive Quelle";

  return (
    <div className="foh-show">
      <section className="foh-recording">
        <h2>
          <button onClick={() => go(14)}>
            Recording
            <ChevronRight />
          </button>
        </h2>
        <div className="foh-scroll">
          {recorders.map((d) => {
            const rec = recording(d, active, !!p.demo, now);
            const title =
              d.name + " · " + (rec.on ? "Aufnahme · " : "") + rec.text;
            return (
              <button
                key={d.id}
                className="foh-recorder"
                title={title}
                aria-label={title}
                onClick={() => open(d)}
              >
                <i className={rec.on ? "error" : "unknown"} />
                <span>{d.name}</span>
                <span className={rec.on ? "" : "unknown"}>{rec.text}</span>
              </button>
            );
          })}
          {!recorders.length && (
            <div className="foh-empty">Keine Recorder eingerichtet</div>
          )}
        </div>
      </section>
      <section className="foh-timecode">
        <h2>
          <button onClick={() => go(10)}>
            Timecode
            <ChevronRight />
          </button>
        </h2>
        <output className={m ? "" : "unknown"}>
          {String(m?.timecode ?? held?.value ?? "--:--:--:--")}
        </output>
        <span
          className={
            held
              ? held.level
              : m?.running === "true"
                ? "ok"
                : m?.running === "false"
                  ? "warning"
                  : "unknown"
          }
          title={ds.find((d) => d.id === (frame ?? held?.frame)?.id)?.name}
        >
          <span>{held?.detail ?? detail}</span>
          {offset && (
            <strong
              className={offset.warn ? "warning" : "tc-delta"}
              title={offset.title}
              aria-label={offset.title + " · " + offset.text}
            >
              {offset.text}
            </strong>
          )}
        </span>
      </section>
    </div>
  );
}

type Metric = "cpu" | "throughput";
type Sample = {
  stamp: number;
  cpu?: number | null;
  throughput?: number | null;
};
type History = {
  demo: boolean;
  now: number;
  chart: Sample[];
  sample: Sample | null;
};

const format = (n: number) =>
  n === 0
    ? "0"
    : n.toLocaleString("de-DE", {
        maximumFractionDigits: n >= 100 ? 0 : n >= 1 ? 1 : 4,
      });
function ceiling(peak: number) {
  const magnitude = 10 ** Math.floor(Math.log10(Math.max(0.001, peak * 1.05)));
  return (
    ([1, 2, 5, 10].find((n) => magnitude * n >= peak * 1.05) ?? 10) * magnitude
  );
}

const Chart = memo(function Chart({
  metric,
  data,
  minutes,
  hint,
}: {
  metric: Metric;
  data?: History;
  minutes: number;
  hint: string;
}) {
  const cpu = metric === "cpu";
  const name = cpu ? "CPU" : "Netzwerk";
  const unit = cpu ? " %" : " Mbit/s";
  const value = data?.sample?.[metric];
  const text = value == null ? "–" : format(value) + unit;
  const points = data?.chart ?? [];
  const end = data?.sample?.stamp ?? 0;
  // History starts with the server. Expand to the selected window as it fills.
  const first = points.find((point) => point[metric] != null)?.stamp ?? end;
  const span = Math.min(minutes * 60, Math.max(5, end - first));
  const start = end - span;
  const seconds = span < 300;
  const max = cpu
    ? 100
    : ceiling(Math.max(value ?? 0, ...points.map((p) => p[metric] ?? 0)));
  const fill = useId();
  const ticks = [0, 1, 2, 3, 4, 5];
  const time = (stamp: number) =>
    new Date(stamp * 1000).toLocaleTimeString("de-DE", {
      hour: "2-digit",
      minute: "2-digit",
      second: seconds ? "2-digit" : undefined,
    });
  // Keep the true time axis, breaking both the stroke and fill at missing
  // measurements, interrupted collection and holes in the 5-minute archive.
  const paths: { line: string; first: number; last: number; stamp: number }[] =
    [];
  let previous: (typeof paths)[number] | undefined;
  for (const point of points) {
    const n = point[metric];
    if (n == null || point.stamp < start || point.stamp > end) {
      previous = undefined;
      continue;
    }
    const x = Math.round(((point.stamp - start) / span) * 10000) / 10;
    const y = Math.round(2000 * (1 - n / max)) / 10;
    const gap = Math.max(15, span / 120, point.stamp < end - 3600 ? 600 : 0);
    if (!previous || point.stamp - previous.stamp > gap) {
      previous = {
        line: "M" + x + " " + y + "h0",
        first: x,
        last: x,
        stamp: point.stamp,
      };
      paths.push(previous);
    } else {
      previous.line += "L" + x + " " + y;
      previous.last = x;
      previous.stamp = point.stamp;
    }
  }

  return (
    <section className={"foh-chart foh-" + metric}>
      <div className="foh-heading">
        <h2>{name}</h2>
        <strong className={value == null ? "unknown" : ""}>{text}</strong>
      </div>
      {!paths.length ? (
        <div className="foh-empty">{hint}</div>
      ) : (
        <div
          className={"foh-plot" + (seconds ? " foh-seconds" : "")}
          role="img"
          aria-label={
            name + " · " + text + " · " + time(start) + " bis " + time(end)
          }
        >
          <svg
            viewBox="0 0 1000 200"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <defs>
              <linearGradient id={fill} x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor="currentColor" stopOpacity=".24" />
                <stop
                  offset="100%"
                  stopColor="currentColor"
                  stopOpacity=".035"
                />
              </linearGradient>
            </defs>
            {ticks.map((n) => (
              <g key={n} className="foh-gridlines">
                <line x1="0" x2="1000" y1={n * 40} y2={n * 40} />
                <line x1={n * 200} x2={n * 200} y1="0" y2="200" />
              </g>
            ))}
            <path className="foh-axes" d="M0 0V200H1000" fill="none" />
            <path
              d={paths
                .map((p) => p.line + "L" + p.last + " 200H" + p.first + "Z")
                .join("")}
              fill={"url(#" + fill + ")"}
            />
            <path
              d={paths.map((p) => p.line).join("")}
              className="foh-trace"
              fill="none"
              stroke="currentColor"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          </svg>
          {ticks.map((n) => (
            <span className="foh-y" key={n} style={{ bottom: n * 20 + "%" }}>
              {format((n * max) / 5)}
              {unit}
            </span>
          ))}
          {ticks.map((n) => (
            <span className="foh-x" key={n} style={{ left: n * 20 + "%" }}>
              {time(start + (n * span) / 5)}
            </span>
          ))}
        </div>
      )}
    </section>
  );
});

function Performance({
  p,
  now,
  minutes,
  active,
  go,
}: Pick<Props, "p" | "minutes" | "go"> & { now: number; active: boolean }) {
  const span = minutes && minutes > 0 ? Math.min(minutes, 360) : 5;
  const result = useSnapshot<History>(
    active ? "/api/system/" + p.id + "?dashboard=true&minutes=" + span : null,
    5000,
  );
  const data =
    active &&
    result?.demo === !!p.demo &&
    result.sample &&
    current(result.sample.stamp, result.now, 15) &&
    now - result.sample.stamp <= 15
      ? result
      : undefined;
  const hint = !active ? "Keine Live-Daten" : "Keine aktuelle Messung";
  return (
    <div className="foh-performance">
      <button
        className="foh-chart-link"
        onClick={() => go(7)}
        aria-label="Systemperformance öffnen"
        title={
          (p.demo ? "Demo · Simulation" : "Haupt-Mac") +
          " · " +
          span +
          " min · Netzwerk RX + TX"
        }
      />
      <Chart metric="cpu" data={data} minutes={span} hint={hint} />
      <Chart metric="throughput" data={data} minutes={span} hint={hint} />
    </div>
  );
}

export default function FohDashboard({
  p,
  ds,
  s,
  events,
  live,
  open,
  go,
  minutes,
  visible = true,
}: Props) {
  const active = live && visible && p.mode === "active";
  return (
    <div className="foh" key={p.id}>
      <Inventory
        ds={ds}
        open={open}
        go={go}
        events={events}
        active={active}
        now={s.now}
      />
      <Show p={p} ds={ds} active={active} now={s.now} go={go} open={open} />
      <Performance
        p={p}
        now={s.now}
        minutes={minutes}
        active={active}
        go={go}
      />
    </div>
  );
}
