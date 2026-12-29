import { useEffect, useState } from "react";
import "./system.css";

type Value = number | null;
type Limits = {
  warning: Value;
  error: Value;
  delay: number;
  hysteresis: number;
};
type Config = { apps: string[]; limits: Record<string, Limits> };
type Trend = { stamp: number; [key: string]: number | undefined };
type Link = {
  name: string;
  ip: string[];
  up: boolean | null;
  speed: Value;
  rx: Value;
  tx: Value;
  rxPct: Value;
  txPct: Value;
  bytes_recv: Value;
  bytes_sent: Value;
  errin: Value;
  errout: Value;
  dropin: Value;
  dropout: Value;
};
type App = {
  name: string;
  pids: number[];
  processes: number;
  uptime: Value;
  cpu: Value;
  ram: Value;
  restarts: number;
  stopped: boolean;
};
type MacStats = {
  wake?: "on" | "off" | "error" | "unknown";
  model?: string | null;
  count: number;
  total: number;
  cpu?: Value;
  ram?: Value;
  available?: Value;
  pressure?: Value;
  swap?: Value;
  appCpu?: Value;
  appRam?: Value;
};
type Light = {
  name: string;
  status: "missing" | "legacy" | "ok";
  stamp?: number;
  interval?: number;
  sample?: MacStats;
};
type Data = {
  lights?: Light[];
  active: boolean;
  chart: Trend[];
  config: Config;
  peaks: Trend;
  levels: Record<string, string>;
  sample: MacStats & {
    stamp: number;
    cpu: Value;
    count: number;
    cores: number[];
    coreTypes: Record<string, number>;
    gpu: Value;
    net: Value;
    ram: number;
    total: number;
    available: number;
    pressure: Value;
    swap: Value;
    thermal: Value;
    free: number;
    totalDisk: number;
    read: Value;
    write: Value;
    volumes: { name: string; total: number; free: number }[];
    battery: Value;
    ac: boolean | null;
    charging: string | null;
    boot: Value;
    links: Link[];
    apps: Record<string, App> | null;
  };
};
const labels: Record<string, string> = {
  cpu: "CPU",
  gpu: "GPU",
  ram: "Arbeitsspeicher",
  net: "Netzwerk · Maximum RX/TX",
  ssd: "SSD frei (GB)",
  pressure: "Speicherdruck",
  thermal: "Thermik",
  power: "Netzversorgung",
};
const colour: Record<string, string> = {
  cpu: "#5bdec7",
  gpu: "#a3a0ff",
  ram: "#f5c061",
  net: "#84b6fb",
};
const fmt = (n: Value | undefined, unit = "", digits = 1) =>
  n == null
    ? "–"
    : n.toLocaleString("de-DE", { maximumFractionDigits: digits }) + unit;
const gb = (n: Value) => fmt(n == null ? null : n / 1e9, " GB");
const rate = (n: Value) => fmt(n == null ? null : n / 1e6, " MB/s");
const age = (seconds: Value) =>
  seconds == null
    ? "–"
    : Math.floor(seconds / 3600) +
      " h " +
      Math.floor((seconds % 3600) / 60) +
      " min";
const urgency: Record<string, string> = {
  warning: "Warnung",
  error: "Fehler",
  critical: "Kritisch",
};
function Editor({
  config,
  pid,
  close,
}: {
  config: Config;
  pid: number;
  close: () => void;
}) {
  const [cfg, set] = useState(config),
    [candidates, list] = useState<string[]>([]),
    [name, type] = useState(""),
    [error, fail] = useState("");
  useEffect(() => {
    fetch("/api/system/apps")
      .then((r) => (r.ok ? r.json() : []))
      .then(list)
      .catch(() => list([]));
  }, []);
  return (
    <section className="settings">
      <h2>Systemgrenzen</h2>
      <p>
        Eine leere Grenze deaktiviert diese Stufe. Prozentwerte für CPU, GPU,
        RAM und Netzwerk. Für die SSD alarmiert ein niedriger Wert. Hysterese in
        derselben Einheit wie die Grenze.
      </p>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Messwert",
                "Warnung",
                "Fehler",
                "Verzögerung (s)",
                "Hysterese",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(cfg.limits).map(([k, l]) => (
              <tr key={k}>
                <td>{labels[k]}</td>
                {(["warning", "error", "delay", "hysteresis"] as const).map(
                  (f) => (
                    <td key={f}>
                      <input
                        type="number"
                        min={0}
                        step={f === "delay" ? 1 : "any"}
                        value={l[f] ?? ""}
                        aria-label={labels[k] + " " + f}
                        onChange={(e) =>
                          set({
                            ...cfg,
                            limits: {
                              ...cfg.limits,
                              [k]: {
                                ...l,
                                [f]:
                                  e.target.value === "" &&
                                  ["warning", "error"].includes(f)
                                    ? null
                                    : +e.target.value,
                              },
                            },
                          })
                        }
                      />
                    </td>
                  ),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Speicherdruck 0 normal, 1 erhöht, 2 kritisch. Thermik 0 normal, 1
        erhöht, 2 ernst, 3 kritisch. Netzversorgung 1 bei Wechsel auf Akku nach
        erkanntem Netzbetrieb.
      </p>
      <h2>Prozesse</h2>
      <div className="views">
        {cfg.apps.map((a) => (
          <button
            key={a}
            onClick={() =>
              set({ ...cfg, apps: cfg.apps.filter((x) => x !== a) })
            }
          >
            {a} ×
          </button>
        ))}
      </div>
      <div className="views">
        <input
          placeholder="Prozessname"
          list="mac-processes"
          value={name}
          onChange={(e) => type(e.target.value)}
        />
        <datalist id="mac-processes">
          {candidates.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </datalist>
        <button
          disabled={!name.trim() || cfg.apps.includes(name.trim())}
          onClick={() => {
            set({ ...cfg, apps: [...cfg.apps, name.trim()] });
            type("");
          }}
        >
          Hinzufügen
        </button>
      </div>
      <div className="views">
        <button
          className="primary"
          onClick={async () => {
            try {
              const r = await fetch("/api/system/" + pid, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(cfg),
              });
              if (r.ok) close();
              else
                fail(
                  r.status === 403
                    ? "Administratorrechte erforderlich"
                    : "Eingaben und Reihenfolge der Grenzen prüfen",
                );
            } catch {
              fail("Speichern fehlgeschlagen");
            }
          }}
        >
          Speichern
        </button>
        <button onClick={close}>Abbrechen</button>
        <span className="error">{error}</span>
      </div>
    </section>
  );
}
function Chart({
  data,
  minutes,
  change,
}: {
  data: Data;
  minutes: number;
  change: (n: number) => void;
}) {
  const [selected, select] = useState(["cpu", "gpu", "ram", "net"]);
  const points = data.chart;
  const end = points.at(-1)?.stamp ?? 0;
  const start = minutes ? end - minutes * 60 : (points[0]?.stamp ?? 0);
  return (
    <section className="trend">
      <div className="views">
        <h2 className="grow">Verlauf · Prozent</h2>
        <select value={minutes} onChange={(e) => change(+e.target.value)}>
          {[1, 5, 15, 60, 360, 0].map((n) => (
            <option key={n} value={n}>
              {n
                ? n < 60
                  ? n + " Minuten"
                  : n / 60 + " Stunden"
                : "Produktion seit Start"}
            </option>
          ))}
        </select>
      </div>
      <div className="views">
        {Object.keys(colour).map((k) => (
          <button
            key={k}
            aria-pressed={selected.includes(k)}
            style={{ color: selected.includes(k) ? colour[k] : "" }}
            onClick={() =>
              select(
                selected.includes(k)
                  ? selected.filter((x) => x !== k)
                  : [...selected, k],
              )
            }
          >
            {selected.includes(k) ? "✓ " : ""}
            {labels[k]} · Spitze {fmt(data.peaks[k], "%")}
          </button>
        ))}
      </div>
      {points.length < 2 ? (
        <p>
          {data.active
            ? "Warte auf zweite Messung …"
            : "Die Verlaufserfassung beginnt mit der Aktivierung einer realen Produktion."}
        </p>
      ) : (
        <>
          <svg
            aria-label="Messwerte von 0 bis 100 Prozent"
            viewBox="0 0 1000 110"
            preserveAspectRatio="none"
          >
            {[0, 25, 50, 75, 100].map((n) => (
              <line
                key={n}
                x1={0}
                x2={1000}
                y1={n + 5}
                y2={n + 5}
                stroke="#313c4b"
              />
            ))}
            {selected.map((k) => {
              let previous: number | undefined;
              const path = points
                .map((p) => {
                  const n = p[k];
                  if (n == null) {
                    previous = undefined;
                    return "";
                  }
                  const cmd =
                    previous == null ||
                    p.stamp - previous >
                      Math.max(15, (3 * (end - start)) / points.length)
                      ? "M"
                      : "L";
                  previous = p.stamp;
                  return (
                    cmd +
                    ((p.stamp - start) / Math.max(1, end - start)) * 1000 +
                    " " +
                    (105 - Math.min(100, n))
                  );
                })
                .join(" ");
              return (
                <path
                  key={k}
                  d={path}
                  stroke={colour[k]}
                  strokeWidth={2}
                  vectorEffect="non-scaling-stroke"
                  fill="none"
                />
              );
            })}
          </svg>
          <div className="row">
            <small className="grow">
              {new Date(start * 1000).toLocaleString("de-DE")} · ältere Werte
              verdichtet
            </small>
            <small>{new Date(end * 1000).toLocaleString("de-DE")}</small>
          </div>
        </>
      )}
    </section>
  );
}
const gib = (n?: Value) => fmt(n == null ? null : n / 2 ** 30, " GiB", 2);

function MacPanel({ title, stats, note, light }: {
  title: string;
  stats?: MacStats;
  note: string;
  light?: Light;
}) {
  return (
    <section className="mac-panel">
      <h2>{title}</h2>
      <small>{note}</small>
      {stats && (
        <>
          <strong>{stats.model || "Prozessor unbekannt"} · {stats.count} Kerne</strong>
          <dl>
            <dt>CPU</dt><dd>{fmt(stats.cpu, " %")}</dd>
            <dt>RAM</dt><dd>{fmt(stats.ram, " %")} von {gib(stats.total)}</dd>
            <dt>Verfügbar</dt><dd>{gib(stats.available)}</dd>
            <dt>Speicherdruck</dt>
            <dd>{stats.pressure == null ? "–" : ["Normal", "Erhöht", "Kritisch"][stats.pressure]}</dd>
            <dt>Swap</dt><dd>{gib(stats.swap)}</dd>
          </dl>
          {light && (
            <small>Show-Modus · {stats.wake === "on" ? "Mac und Display wach"
              : stats.wake === "off" ? "Wachschutz aus"
              : stats.wake === "error" ? "Wachschutz nicht vollständig bestätigt"
              : "Keine Bestätigung"}</small>
          )}
          {light && (
            <small>{light.name} · CPU {fmt(stats.appCpu, " %")} · RAM {gib(stats.appRam)}</small>
          )}
        </>
      )}
    </section>
  );
}

function Dashboard({ pid }: { pid: number }) {
  const [data, set] = useState<Data>(),
    [minutes, change] = useState(5),
    [edit, toggle] = useState(false),
    [lost, disconnected] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const r = await fetch("/api/system/" + pid + "?minutes=" + minutes, {
          signal: abort.signal,
          cache: "no-store",
        });
        if (!r.ok) throw Error();
        const next: Data = await r.json();
        if (!abort.signal.aborted) {
          set(next);
          disconnected(Date.now() / 1000 - next.sample.stamp > 15);
        }
      } catch {
        if (!abort.signal.aborted) disconnected(true);
      }
    }
    load();
    const timer = setInterval(load, 5000);
    return () => {
      abort.abort();
      clearInterval(timer);
    };
  }, [pid, minutes, edit]);
  if (!data?.sample.stamp)
    return (
      <p>
        {lost
          ? "Systemdaten nicht verfügbar"
          : "Systemmessung wird initialisiert …"}
      </p>
    );
  const d = data.sample;
  const unavailable = "Nicht verfügbar";
  const cards = [
    [
      "cpu",
      fmt(d.cpu, "%"),
      d.count +
        " Kerne · " +
        (Object.entries(d.coreTypes)
          .map(([k, n]) => n + " " + k)
          .join(" / ") || "Kerntypen nicht verfügbar"),
    ],
    [
      "gpu",
      fmt(d.gpu, "%"),
      d.gpu == null
        ? unavailable + " · kein eindeutiger GPU-Zähler"
        : "IORegistry · Geräteauslastung",
    ],
    [
      "ram",
      fmt(d.ram, "%"),
      gib(d.total - d.available) +
        " / " +
        gib(d.total) +
        " · " +
        gib(d.available) +
        " verfügbar",
    ],
    [
      "ssd",
      gb(d.free),
      gb(d.totalDisk) +
        " gesamt · Lesen " +
        rate(d.read) +
        " / Schreiben " +
        rate(d.write),
    ],
    [
      "pressure",
      d.pressure == null
        ? unavailable
        : ["Normal", "Erhöht", "Kritisch"][d.pressure],
      "Swap " + gib(d.swap) + (d.pressure == null ? " · kein Drucksensor" : ""),
    ],
    [
      "thermal",
      d.thermal == null
        ? unavailable
        : ["Normal", "Erhöht", "Ernst", "Kritisch"][d.thermal],
      d.thermal == null
        ? "Kein macOS-Thermikwert"
        : "NSProcessInfo · Systemstatus",
    ],
    [
      "power",
      d.ac == null ? unavailable : d.ac ? "Netzteil" : "Akku",
      d.battery == null
        ? "Keine Batteriedaten"
        : fmt(d.battery, "%") +
          " · " +
          ({
            charging: "Lädt",
            charged: "Geladen",
            discharging: "Entlädt",
            "not charging": "Lädt nicht",
          }[d.charging || ""] || "Ladestatus unbekannt"),
    ],
    [
      "net",
      fmt(d.net, "%"),
      "Höchster RX- oder TX-Wert bei bekannter Geschwindigkeit",
    ],
  ];
  return (
    <div className="mac-metrics">
      <div className="views">
        <div className="grow">
          <h2>{data.lights?.length ? "Mac-Vergleich" : "Server · Lokale Live-Daten"}</h2>
          <small>
            Haupt-Mac · Stand {new Date(d.stamp * 1000).toLocaleTimeString("de-DE")} ·{" "}
            {d.boot
              ? "Start " +
                new Date(d.boot * 1000).toLocaleString("de-DE") +
                " · " +
                age(d.stamp - d.boot)
              : "Startzeit unbekannt"}{" "}
            · {data.active ? "Grenzen aktiv" : "Keine Produktionsalarme"}
          </small>
        </div>
        <button onClick={() => toggle(!edit)}>Prozesse & Grenzen</button>
      </div>
      {edit && (
        <Editor config={data.config} pid={pid} close={() => toggle(false)} />
      )}
      {lost && (
        <p role="alert">
          Messung veraltet oder Verbindung verloren · letzter Stand
        </p>
      )}
      {!!data.lights?.length && !lost && (
        <>
          <div className="mac-comparison">
            <MacPanel title="Haupt-Mac" stats={d} note="StageWatch · alle 5 s" />
            {data.lights.map((light, i) => (
              <MacPanel key={i} title={data.lights!.length > 1 ? "Licht-Mac · " + light.name : "Licht-Mac"}
                light={light} stats={light.sample}
                note={light.status === "legacy" ? "Agent verbunden · Für Systemwerte auf Version 0.4 aktualisieren"
                  : light.status === "ok" && light.stamp
                    ? "Empfangen " + new Date(light.stamp * 1000).toLocaleTimeString("de-DE") + " · Intervall " + light.interval + " s"
                    : "Kein aktueller Heartbeat"} />
            ))}
          </div>
          <small>CPU seit der vorigen Messung · App-CPU je Kern (über 100 % möglich) · Die folgenden Details und Grenzen gelten für den Haupt-Mac.</small>
        </>
      )}
      <div className="mac-cards">
        {cards.map(([k, v, hint]) => (
          <section key={k}>
            <h2>{labels[k]}</h2>
            <strong className={lost ? "" : data.levels[k]}>{v}</strong>
            <small>{hint}</small>
            {!lost && data.levels[k] && (
              <b className={data.levels[k]}>{urgency[data.levels[k]]}</b>
            )}
          </section>
        ))}
      </div>
      <details>
        <summary>CPU je Kern</summary>
        <div className="views">
          {d.cores.map((v, i) => (
            <span key={i}>
              Kern {i + 1} · {fmt(v, "%")}
            </span>
          ))}
        </div>
      </details>
      <Chart data={data} minutes={minutes} change={change} />
      <section className="processTable">
        <h2>Lokale Prozesse</h2>
        <p>
          Prozessstatus ohne Funktionsnachweis. CPU je Kern bis 100 %, RAM als
          Summe der residenten Speicheranteile.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Anwendung",
                  "Status",
                  "Haupt-PID",
                  "Prozesse",
                  "Laufzeit",
                  "CPU",
                  "RAM",
                  "Neustarts",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.values(d.apps || {}).map((x) => (
                <tr key={x.name}>
                  <td>{x.name}</td>
                  <td>
                    {lost
                      ? "Veraltet"
                      : x.pids.length
                        ? "Aktiv"
                        : x.stopped
                          ? "Beendet"
                          : "Nicht erkannt"}
                  </td>
                  <td>{x.pids.join(", ") || "–"}</td>
                  <td>{x.processes}</td>
                  <td>{age(x.uptime)}</td>
                  <td>{fmt(x.cpu, "%")}</td>
                  <td>{gib(x.ram)}</td>
                  <td>{x.restarts}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!d.apps && <p>Kein Zugriff auf die Prozessliste</p>}
      </section>
      <section>
        <h2>Netzwerkschnittstellen</h2>
        <p>
          Vollduplex · Empfang und Sendung getrennt · ohne Linkrate keine
          Prozentangabe
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Interface",
                  "IPv4",
                  "Link",
                  "RX",
                  "TX",
                  "Gesamt RX/TX",
                  "Fehler RX/TX",
                  "Verworfen RX/TX",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {d.links.map((x) => (
                <tr key={x.name}>
                  <td>{x.name}</td>
                  <td>{x.ip.join(", ") || "–"}</td>
                  <td>
                    {x.up == null ? "Unbekannt" : x.up ? "Aktiv" : "Inaktiv"}
                    <small>{fmt(x.speed, " Mbit/s")}</small>
                  </td>
                  <td>
                    {fmt(x.rx, " Mbit/s", 3)}
                    <small>{fmt(x.rxPct, "%")}</small>
                  </td>
                  <td>
                    {fmt(x.tx, " Mbit/s", 3)}
                    <small>{fmt(x.txPct, "%")}</small>
                  </td>
                  <td>
                    {gb(x.bytes_recv)} / {gb(x.bytes_sent)}
                  </td>
                  <td>
                    {fmt(x.errin)} / {fmt(x.errout)}
                  </td>
                  <td>
                    {fmt(x.dropin)} / {fmt(x.dropout)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section>
        <h2>Weitere lokale Volumes</h2>
        {d.volumes.length ? (
          d.volumes.map((x) => (
            <p key={x.name}>
              {x.name} · {gb(x.free)} frei von {gb(x.total)}
            </p>
          ))
        ) : (
          <p>Keine weiteren Volumes erkannt</p>
        )}
      </section>
      <small>
        – bedeutet nicht verfügbar. Mögliche Gründe sind eine fehlende zweite
        Messung, eingeschränkte Rechte oder eine fehlende
        Betriebssystem-Schnittstelle.
      </small>
    </div>
  );
}
export default function System({ pid }: { pid: number }) {
  return <Dashboard key={pid} pid={pid} />;
}
