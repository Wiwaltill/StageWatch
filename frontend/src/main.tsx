import { AutoSetup } from "./AutoSetup";
import FohDashboard from "./FohDashboard";
import {
  useCommand,
  desktop,
  useDesktop,
  native,
  localAction,
} from "./Desktop";
import { ExternalLink, PanelsTopLeft } from "lucide-react";
import { MapView } from "./Switches";
import Extras from "./Extras";
import Navigation from "./Navigation";
import Widgets from "./Widgets";
import Transfer from "./Transfer";
import Diagnostics from "./Diagnostics";
import RadioPage, { Fields as AudioFields } from "./Audio";
import Video, { Fields as VideoFields } from "./Video";
import Backups from "./Backups";
import Show, { Fields as ShowFields } from "./Show";
import { Account, Login, type Session } from "./Login";
import Recording, { Fields as RecordingFields } from "./Recording";
import Switches, { Fields as SwitchesFields } from "./Switches";
import System from "./System";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Server,
  Layers,
  ChevronDown,
  Search,
  Plus,
  CheckCircle2,
  TriangleAlert,
  CircleX,
  CircleHelp,
  Wrench,
  AudioLines,
  Lightbulb,
  Video as VideoIcon,
  Network,
  ChevronRight,
  Check,
  X,
  Clock3,
  Bell,
  Radio,
  ArrowRight,
  Monitor,
} from "lucide-react";
import "./style.css";
import Alarm from "./Alarm";
import {
  Operations,
  AssessmentTag,
  type Ops,
  type Assessment,
} from "./Operations";

const labels = {
  unconfigured: "Nicht konfiguriert",
  info: "Information",
  critical: "Kritisch",
  stale: "Veraltet",
  ok: "Funktionsfähig",
  warning: "Warnung",
  error: "Fehler",
  unknown: "Unbekannt",
  maintenance: "Wartung",
};
type Level = keyof typeof labels;
const levels = (Object.keys(labels) as Level[]).filter(
  (l) => l !== "critical" && l !== "info",
);
const icons = {
  unconfigured: CircleHelp,
  info: CircleHelp,
  critical: TriangleAlert,
  stale: Clock3,
  ok: CheckCircle2,
  warning: TriangleAlert,
  error: CircleX,
  unknown: CircleHelp,
  maintenance: Wrench,
};
const trades: Record<string, typeof Server> = {
  Audio: AudioLines,
  Licht: Lightbulb,
  Video: VideoIcon,
  Netzwerk: Network,
};
const pages = [
  "Dashboard",
  "Geräte",
  "Produktionen",
  "Störungen",
  "Systemcheck",
  "Erwartungsmatrix",
  "Betriebsphasen",
  "Systemperformance",
  "Audio und Funk",
  "Signalwege",
  "Licht und Timecode",
  "Einstellungen",
  "Sicherungen",
  "Diagnose",
  "Recording",
  "Netzwerk",
  "Netzwerktopologie",
  "Video und NDI",
  "Checklisten",
  "Netzwerke",
  "Integrationen",
  "Benutzerverwaltung",
  "Über StageWatch",
  "Ereignisprotokoll",
];
type Segment = {
  name: string;
  vlan: number | null;
  interface: string;
  local_ip: string | null;
  routed: boolean;
  anchor: number | null;
};
type Settings = {
  layout?: Record<string, number[]>;
  networks: Segment[];
  companion: string | null;
  companion_port: number | null;
  timer_port: number | null;
};
export type Production = {
  mode: string;
  ops: Ops;
  id: number;
  name: string;
  demo: number;
  settings: Settings;
};
type Result = {
  stamp: number;
  metrics: Record<string, unknown>;
  network: Level;
  communication: Level;
  operation: Level;
  signal: Level;
};

export type Device = {
  options: Record<string, string>;
  assessment: Assessment;
  capabilities: string[];
  metrics: string[];
  previews: [Assessment["rules"], string][];
  id: number;
  name: string;
  production: number;
  trade: string;
  location: string;
  host: string | null;
  port: number;
  kind: string;
  checks: string[];
  dependencies: number[];
  segment: string;
  switch: number | null;
  switch_port: string;
  source: number | null;
  instance: string;
  expected: string;
  variables: Record<string, string>;
  profile: string;
  results: Record<string, Result>;
  success: number | null;
  signal: Level;
  blocked: string[];
  outage: boolean;
  stale: boolean;
  maintenance: boolean;
  alerts: string;
  status: Level;
  network: Level;
  communication: Level;
  operation: Level;
  checked: number | null;
};
export type EventRow = {
  phase: string;
  closure: string;
  mute: number;
  id: number;
  name: string;
  production: number;
  device: number;
  level: Level;
  reason: string;
  start: number;
  end: number | null;
  ack: number | null;
};
export type State = {
  healthy?: boolean;
  system?: Record<string, number | null>;
  labels: Record<string, string>;
  scenes: string[];
  productions: Production[];
  devices: Device[];
  incidents: EventRow[];
  now: number;
  adapters: string[];
  kinds: string[];
  variables: Record<string, string[]>;
};
type Editor =
  | { kind: "devices"; item?: Device }
  | { kind: "productions"; item?: Production };
const time = (n: number) => new Date(n * 1000).toLocaleTimeString("de-DE");
const duration = (n: number) =>
  [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
function Badge({ level }: { level: Level }) {
  return (
    <span className={"badge " + level}>
      <i />
      {labels[level]}
    </span>
  );
}
function App({ session }: { session: Session }) {
  const { active: rendering, prefs } = useDesktop();
  const [phaseOpen, phaseToggle] = useState(false),
    [tools, toolbar] = useState(false),
    [intent, signal] = useState(""),
    [highlight, point] = useState(0);
  const [layout, chooseLayout] = useState(desktop?.layout || "");
  const [older, more] = useState<EventRow[]>([]),
    [finished, done] = useState(false);
  const [technical, setTechnical] = useState(false);
  const [issuesOnly, setIssuesOnly] = useState(false);
  const [settings, configure] = useState<Production>(),
    [grouping, by] = useState<"trade" | "location" | "segment">("trade"),
    [view, focusOn] = useState("Alle");
  const [s, set] = useState<State>(),
    [live, connect] = useState(false),
    [pid, select] = useState(
      desktop
        ? desktop.production ||
            (desktop.preferences?.loadLastProduction === false
              ? 0
              : Number(localStorage.production))
        : Number(localStorage.production),
    ),
    [page, go] = useState(
      desktop && pages[desktop.page]
        ? desktop.page
        : window.location.hash === "#settings"
          ? 11
          : 0,
    ),
    [filter, show] = useState(""),
    [query, search] = useState(""),
    [trade, group] = useState(""),
    [location, locate] = useState(""),
    [editor, edit] = useState<Editor>(),
    [configured, setConfigured] = useState(false),
    [full, expand] = useState(false);
  useEffect(() => {
    let socket: WebSocket,
      last = 0,
      retry: number;
    function open() {
      last = Date.now();
      socket = new WebSocket(
        (window.location.protocol === "https:" ? "wss://" : "ws://") +
          window.location.host +
          "/ws?v=3",
      );
      socket.onmessage = (e) => {
        last = Date.now();
        const delta = JSON.parse(e.data);
        set((prev) => ({ ...prev, ...delta }));
        connect(delta.healthy === true);
      };
      socket.onclose = () => {
        fetch("/api/session")
          .then((r) => r.json())
          .then((j) => {
            if (!j.role || j.name !== session.name || j.role !== session.role)
              window.location.reload();
          })
          .catch(() => {});
        connect(false);
        retry = window.setTimeout(open, 1500);
      };
    }
    if (!rendering) {
      connect(false);
      return;
    }
    open();
    const timer = setInterval(() => {
      if (last && Date.now() - last > 4500) {
        connect(false);
        socket.close();
      }
    }, 1000);
    document.onfullscreenchange = () => {
      if (!desktop && !document.fullscreenElement) expand(false);
    };
    function wake() {
      if (Date.now() - last > 4500) {
        connect(false);
        socket.close();
      }
    }
    document.addEventListener("visibilitychange", wake);
    window.addEventListener("stagewatch-wake", wake);
    return () => {
      document.onfullscreenchange = null;
      document.removeEventListener("visibilitychange", wake);
      window.removeEventListener("stagewatch-wake", wake);
      clearInterval(timer);
      clearTimeout(retry);
      socket.onclose = null;
      socket.close();
    };
  }, [rendering]);
  const selected =
    s?.productions.find((x) => x.id === pid) ?? s?.productions[0];
  useCommand((a) => {
    if (a === "wake") {
      window.dispatchEvent(new Event("stagewatch-wake"));
      return;
    }
    if (!selected) return;
    if (a === "monitor") {
      expand(!full);
      return;
    }
    if (a === "phase") {
      expand(false);
      phaseToggle(true);
      window.requestAnimationFrame(() =>
        document.querySelector<HTMLSelectElement>(".phasebar select")?.focus(),
      );
      return;
    }
    if (a === "alarm") return;
    const routes: Record<string, number> = {
      dashboard: 0,
      monitoring: 7,
      production: 2,
      account: 11,
      diagnostics: 13,
      backups: 12,
      incidents: 3,
      check: 4,
      import: 2,
      export: 2,
      backup: 12,
      newProduction: 2,
      layouts: 0,
      lock: 0,
      resources: 7,
      diagnosticExport: 13,
    };
    if (/^incidents:\d+:\d+$/.test(a)) {
      const [, id, eid] = a.split(":");
      if (!s?.productions.some((x) => x.id === +id)) return;
      change(+id);
      navigate(3);
      point(+eid);
      expand(false);
      return;
    }
    if (!Object.hasOwn(routes, a)) return;
    if (
      [
        "import",
        "export",
        "newProduction",
        "backup",
        "backups",
        "diagnosticExport",
        "lock",
      ].includes(a) &&
      session.role !== "admin"
    ) {
      alert("Administratorrechte erforderlich.");
      return;
    }
    if (a === "check" && session.role === "view") {
      alert("Bedienrechte erforderlich.");
      return;
    }
    expand(false);
    navigate(routes[a]);
    if (a === "newProduction") edit({ kind: "productions" });
    if (a === "layouts" || a === "lock") toolbar(true);
    signal(a);
  });
  useEffect(() => {
    if (!selected) return;
    native("view", {
      production: selected.id,
      page,
      layout,
      pageTitle: pages[page] + " · " + selected.name,
    });
  }, [selected?.id, selected?.name, page, layout]);
  useEffect(() => {
    if (selected) native("ready");
  }, [!!selected]);
  useEffect(() => {
    if (highlight)
      document
        .getElementById("incident-" + highlight)
        ?.scrollIntoView({ block: "center" });
  }, [highlight]);
  useEffect(() => {
    if (!intent || !selected) return;
    if (intent === "lock" || intent === "layouts") {
      return;
    }
    if (intent === "import" || intent === "export") {
      const el = document.querySelector<HTMLDetailsElement>(".swTransfer");
      if (el) {
        el.open = true;
        el.querySelector<HTMLElement>(
          intent === "import" ? "input[type=file]" : ".transferActions button",
        )?.focus();
      }
    }
    if (intent === "diagnosticExport")
      (() => {
        const a = document.createElement("a");
        a.href = "/api/diagnostics.zip";
        a.download = "StageWatch-Diagnose.zip";
        a.click();
      })();
    if (intent === "check") document.getElementById("start-check")?.click();
    signal("");
  }, [intent, selected?.id]);

  if (!s) return <main>Verbindung zu StageWatch wird hergestellt …</main>;
  const p = s.productions.find((x) => x.id === pid) ?? s.productions[0];
  const ds = s.devices
    .filter((d) => d.production === p.id)
    .map((d): Device =>
      live || !d.checked
        ? d
        : {
            ...d,
            stale: true,
            status: "stale",
            network: "unknown",
            communication: "unknown",
            operation: "unknown",
            signal: "unknown",
          },
    );
  const events = s.incidents.filter((e) => e.production === p.id);
  const active = events.filter((e) => !e.end);
  const alerts = active.filter((e) => {
    const a = ds.find((d) => d.id === e.device)?.alerts || "all";
    return (
      live &&
      !e.ack &&
      e.level !== "info" &&
      !(e.mute > s.now) &&
      (a === "all" ||
        a === e.level ||
        (a === "error" && e.level === "critical"))
    );
  });
  const unique = (k: "trade" | "location") =>
    Array.from(new Set(ds.map((d) => d[k])));
  const views: Record<string, (x: Device) => boolean> = {
    Alle: () => true,
    Unerwartet: (x) =>
      ![
        "Erfüllt",
        "Wartung",
        "Keine Anforderung",
        "Nicht konfiguriert",
      ].includes(x.assessment.state),
    Netzwerk: (x) => !!x.segment || x.trade === "Netzwerk",
    Funktechnik: (x) => /QLXD|Wireless/.test(x.name),
    Video: (x) => x.trade === "Video",
    Recording: (x) => x.checks.includes("Sony"),
    NDI: (x) => x.kind === "Netzwerkstream" || x.profile === "Decoder",
    Timecode: (x) => x.kind === "Timecode-Signal",
    Abhängigkeiten: (x) => !!(x.blocked.length || x.outage),
  };
  const visible = ds.filter(
    (d) =>
      views[view](d) &&
      (!filter || d.status === filter) &&
      (!trade || trade === d.trade) &&
      (!location || location === d.location) &&
      [d.name, d.host, d.trade, d.location]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  visible.sort((a, b) => a[grouping].localeCompare(b[grouping], "de"));
  function priority(x: Device) {
    if (x.status === "error" || x.status === "critical") return 0;
    if (
      x.status === "warning" ||
      x.status === "stale" ||
      x.outage ||
      x.blocked.length ||
      (live && views.Unerwartet(x))
    )
      return 1;
    return 2;
  }
  const compact = visible
    .slice()
    .sort(
      (a, b) =>
        priority(a) - priority(b) ||
        a.name.localeCompare(b.name, "de", { numeric: true }),
    );
  const issues = compact.filter((x) => priority(x) < 2);
  function reset() {
    setIssuesOnly(false);
    focusOn("Alle");
    show("");
    search("");
    group("");
    locate("");
  }
  function change(id: number) {
    more([]);
    done(false);
    localStorage.production = id;
    select(id);
    chooseLayout("");
    setConfigured(false);
    phaseToggle(false);
    toolbar(false);
    point(0);
    reset();
    edit(undefined);
  }
  function navigate(n: number) {
    more([]);
    done(false);
    go(n);
    phaseToggle(false);
    toolbar(false);
    signal("");
    point(0);
    window.scrollTo(0, 0);
    reset();
  }
  async function request(url: string, body?: object, remove = false) {
    try {
      const r = await fetch("/api/" + url, {
        method: remove ? "DELETE" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await r.json();
      if (!r.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Bitte Eingaben und IPv4-Adresse prüfen.",
        );
      return data;
    } catch (e) {
      alert(e instanceof Error ? e.message : "Server nicht erreichbar");
      return false;
    }
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!editor) return;
    const form = new FormData(e.currentTarget);
    const data = Object.fromEntries(form);
    const options = {
      ...(editor.kind === "devices" ? editor.item?.options : {}),
    };
    for (const k of Object.keys(data))
      if (k.startsWith("opt.")) {
        options[k.slice(4)] = String(data[k]);
        delete data[k];
      }
    const template = data.template;
    delete data.template;
    const mappings = String(data.variables || "")
      .split("\n")
      .filter((x) => x.trim())
      .map((x) => x.split("=").map((y) => y.trim()));
    if (mappings.some((x) => x.length !== 2 || !x[0] || !x[1]))
      return alert("Pro Zeile Schlüssel=Variable eintragen");

    const id = editor.item?.id;
    const result = await request(
      editor.kind +
        (id ? "?id=" + id : template ? "?template=" + template : ""),
      editor.kind === "devices"
        ? {
            ...data,
            trade: String(data.trade).trim() || "Offen",
            location: String(data.location).trim() || "Offen",
            options,
            production: p.id,
            maintenance: !!data.maintenance,
            port: Number(data.port || 443),
            host: data.host || null,
            checks: p.demo ? ["Demo"] : form.getAll("checks"),
            dependencies: form.getAll("dependencies").map(Number),
            switch: Number(data.switch) || null,
            source: Number(data.source) || null,
            variables: Object.fromEntries(mappings),
            profile: editor.item?.profile || "",
          }
        : data,
    );
    if (result !== false) {
      edit(undefined);
      if (!id || editor.kind === "productions") reset();
      if (editor.kind === "productions") change(result);
    }
  }
  function incident(e: EventRow, compact = false) {
    const Icon = icons[e.level];
    return (
      <div
        key={e.id}
        id={"incident-" + e.id}
        className={"event" + (highlight === e.id ? " selectedIncident" : "")}
      >
        <Icon size={18} className={e.level} />
        <div className="grow">
          <strong>{e.name}</strong>
          <small>
            {e.reason} · {labels[e.level]} · {e.phase} {e.closure}{" "}
            {e.mute > s!.now ? " · Stumm bis " + time(e.mute) : ""}
          </small>
          <small>
            {!compact &&
              new Date(e.start * 1000).toLocaleDateString("de-DE") + " "}
            {time(e.start)} {e.end ? " – " + time(e.end) : ""} ·{" "}
            {duration((e.end ?? s!.now) - e.start)}
          </small>
        </div>
        {!compact && session.role !== "view" && !e.end && (
          <button
            onClick={() => {
              const m = prompt(
                "Stummschalten in Minuten (0 zum Aufheben)",
                "10",
              );
              if (m !== null) request("mute/" + e.id + "?minutes=" + Number(m));
            }}
          >
            Stumm
          </button>
        )}
        {e.ack ? (
          <small>Quittiert {time(e.ack)}</small>
        ) : !e.end ? (
          <button
            disabled={session.role === "view"}
            title="Quittieren"
            aria-label={"Quittieren " + e.name}
            onClick={() => request("ack/" + e.id)}
          >
            <Check size={16} />
          </button>
        ) : (
          <small>Beendet</small>
        )}
      </div>
    );
  }
  const phase = p.ops.plan.phases.find((x) => x.id === p.ops.active);
  const rgb = phase?.color
    ?.match(/^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i)
    ?.slice(1)
    .map((hex) => parseInt(hex, 16) / 255)
    .map((v) =>
      v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4),
    );
  const phaseText =
    rgb && rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722 < 0.18
      ? "white"
      : "#071417";
  const d = editor?.kind === "devices" ? editor.item : undefined;
  return (
    <>
      <Navigation
        pages={pages}
        p={p}
        updated={s.now}
        page={page}
        go={navigate}
        live={live}
        monitor={full}
        admin={session.role === "admin"}
        alertCount={alerts.length}
        halt={events.some((e) => e.level === "critical" && (!e.ack || !e.end))}
        toggle={() => {
          if (full) {
            expand(false);
            if (document.fullscreenElement) void document.exitFullscreen();
          } else {
            expand(true);
            if (!desktop)
              document.documentElement.requestFullscreen?.().catch(() => {});
          }
        }}
      />
      <main
        className={
          "workspace " +
          (full ? "bigscreen " : "") +
          (page === 0 ? "dashboard" : "")
        }
        data-role={session.role}
      >
        <Alarm
          p={p}
          ds={ds}
          s={s}
          events={events}
          live={live}
          request={request}
          viewOnly={session.role === "view"}
        />
        <div className="heading">
          <h1>{pages[page]}</h1>
          {desktop && (
            <button
              className="plain subtle"
              aria-label="In neuem Fenster öffnen"
              title="In neuem Fenster öffnen"
              onClick={() => native("new", { page, production: p.id, layout })}
            >
              <ExternalLink />
            </button>
          )}
          {page === 0 && (
            <button
              className="plain subtle"
              aria-label="Dashboard anpassen"
              title="Dashboard-Layouts"
              aria-expanded={tools}
              onClick={() => toolbar(!tools)}
            >
              <PanelsTopLeft />
            </button>
          )}
          <div className="grow" />
          <div className="row selector">
            {!!p.demo && <em>DEMO</em>}
            {!p.demo && p.mode !== "active" && (
              <button className="inactive" onClick={() => navigate(2)}>
                {
                  (
                    {
                      draft: "Entwurf",
                      paused: "Pausiert",
                      archived: "Archiviert",
                    } as Record<string, string>
                  )[p.mode]
                }{" "}
                · Keine Abfragen
              </button>
            )}
            <label className="picker">
              <span>Produktion</span>
              <select
                aria-label="Aktive Produktion"
                value={p.id}
                onChange={(e) => change(+e.target.value)}
              >
                {s.productions.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
              </select>
              <ChevronDown />
            </label>
            <button
              className="phaseChoice"
              aria-expanded={phaseOpen}
              title="Betriebsphase auswählen"
              onClick={() => phaseToggle(!phaseOpen)}
              style={{ backgroundColor: phase?.color, color: phaseText }}
            >
              {phase?.name}
            </button>
            {page === 0 && <div className="clock">{time(s.now)}</div>}
          </div>
          {(page === 1 || page === 2) && session.role === "admin" && (
            <button
              className="primary"
              onClick={() =>
                edit(page === 1 ? { kind: "devices" } : { kind: "productions" })
              }
            >
              <Plus />
              {page === 1 ? "Gerät hinzufügen" : "Neue Produktion"}
            </button>
          )}
        </div>
        {!full && (
          <Operations
            expanded={phaseOpen || [4, 5, 6].includes(page)}
            key={"ops-" + p.id}
            p={p}
            ds={ds}
            s={s}
            page={page}
            go={navigate}
            alerts={alerts}
            live={live}
          />
        )}
        {page === 0 && (
          <Widgets
            key={"widgets-" + p.id}
            p={p}
            ds={ds}
            s={s}
            events={events}
            monitor={full}
            live={live}
            admin={session.role === "admin"}
            tools={tools}
            selected={layout}
            choose={chooseLayout}
            lockRequested={intent === "lock"}
            editRequested={intent === "layouts"}
            visible={rendering}
            handled={() => signal("")}
            onConfigured={setConfigured}
          />
        )}
        {page === 0 && !configured && (
          <FohDashboard
            visible={rendering}
            p={p}
            ds={ds}
            s={s}
            events={events}
            live={live}
            open={(item: Device) => edit({ kind: "devices", item })}
            go={navigate}
            minutes={prefs.minutes || 10}
          />
        )}
        {page === 1 && (
          <div className="deviceBar">
            <label className="search">
              <Search />
              <input
                type="search"
                aria-label="Gerät suchen"
                placeholder="Name, IP, Gewerk oder Standort"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            {!p.demo && session.local && session.role === "admin" && (
              <AutoSetup
                key={p.id}
                name={p.name}
                active={p.mode === "active"}
                devices={live ? ds : []}
                run={() => request("auto-setup/" + p.id, {})}
                edit={(id) => {
                  const item = ds.find((x) => x.id === id);
                  if (item) edit({ kind: "devices", item });
                }}
              />
            )}
            {!technical && (
              <button
                aria-pressed={issuesOnly}
                onClick={() => setIssuesOnly(!issuesOnly)}
              >
                Auffällig · {issues.length}
              </button>
            )}
            <button
              onClick={() => {
                setTechnical(!technical);
                reset();
                search(query);
              }}
            >
              {technical ? "Kompaktansicht" : "Technische Ansicht"}
            </button>
          </div>
        )}
        {page === 1 && !technical && (
          <section className="deviceList" aria-label="Geräteübersicht">
            {(issuesOnly ? issues : compact).map((x) => {
              const incident = live && active.find((e) => e.device === x.id);
              const hint = x.outage
                ? "Netzreferenz ausgefallen"
                : x.blocked.length
                  ? "Prüfen · " + x.blocked.join(", ")
                  : incident
                    ? incident.reason
                    : live && views.Unerwartet(x)
                      ? x.assessment.detail || x.assessment.state
                      : !x.checks.length
                        ? "Keine Prüfung eingerichtet"
                        : x.host || x.kind;
              const Icon = trades[x.trade] || Monitor;
              return (
                <button
                  key={x.id}
                  onClick={() => edit({ kind: "devices", item: x })}
                >
                  <Icon />
                  <strong>{x.name}</strong>
                  <span className="place">
                    {[x.trade, x.location]
                      .filter((v) => v !== "Offen")
                      .join(" · ")}
                  </span>
                  <span className="hint">{hint}</span>
                  <Badge level={x.status} />
                  <ChevronRight />
                </button>
              );
            })}
            {!(issuesOnly ? issues : compact).length && (
              <p>
                {issuesOnly
                  ? "Keine Auffälligkeiten in dieser Auswahl."
                  : "Keine passenden Geräte."}
                {(issuesOnly || query) && (
                  <button onClick={reset}>Alle anzeigen</button>
                )}
              </p>
            )}
          </section>
        )}
        {page === 1 && technical && (
          <>
            <div className="views">
              {Object.keys(views).map((k) => (
                <button
                  key={k}
                  className={view === k ? "primary" : ""}
                  onClick={() => {
                    reset();
                    focusOn(k);
                  }}
                >
                  {k}
                  {k === "Abhängigkeiten"
                    ? " · " + ds.filter(views[k]).length
                    : ""}
                </button>
              ))}
              <div className="grow" />
              {!p.demo && (
                <button onClick={() => configure(p)}>
                  <Network />
                  Netze & Schnittstellen
                </button>
              )}
            </div>
            {!p.demo && (
              <Overview
                ds={ds}
                open={(x) => edit({ kind: "devices", item: x })}
              />
            )}
          </>
        )}
        {page === 1 && technical && (
          <div>
            <section>
              <div className="sectionTitle">
                <h2>
                  Geräteübersicht{" "}
                  <small>
                    {visible.length} / {ds.length}
                  </small>
                </h2>
              </div>
              <div className="filters">
                <select
                  aria-label="Gruppieren"
                  value={grouping}
                  onChange={(e) => by(e.target.value as typeof grouping)}
                >
                  <option value="trade">Nach Gewerk</option>
                  <option value="location">Nach Standort</option>
                  <option value="segment">Nach Netzwerk</option>
                </select>
                {(["trade", "location"] as const).map((k) => (
                  <select
                    key={k}
                    value={k === "trade" ? trade : location}
                    onChange={(e) =>
                      (k === "trade" ? group : locate)(e.target.value)
                    }
                  >
                    <option value="">
                      {k === "trade" ? "Alle Gewerke" : "Alle Standorte"}
                    </option>
                    {unique(k).map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                ))}
                <select value={filter} onChange={(e) => show(e.target.value)}>
                  <option value="">Alle Status</option>
                  {levels.map((l) => (
                    <option key={l} value={l}>
                      {labels[l]}
                    </option>
                  ))}
                </select>
                {(filter || trade || location || query) && (
                  <button onClick={reset}>
                    <X />
                  </button>
                )}
              </div>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Gerät",
                        "Gewerk",
                        "Standort",
                        "Netz",
                        "Komm.",
                        "Betrieb",
                        "Signal",
                        "Status",
                        "",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((x, index) => {
                      const Icon = trades[x.trade] || Monitor;
                      const deps = ds.filter((y) =>
                        [...x.dependencies, x.switch, x.source].includes(y.id),
                      );
                      return (
                        <React.Fragment key={x.id}>
                          {visible[index - 1]?.[grouping] !== x[grouping] && (
                            <tr className="groupRow">
                              <td colSpan={9}>
                                {x[grouping] || "Ohne Netzwerk"}
                              </td>
                            </tr>
                          )}
                          <tr
                            key={x.id}
                            onClick={() => edit({ kind: "devices", item: x })}
                          >
                            <td>
                              <div className="row">
                                <span className="deviceIcon">
                                  <Icon />
                                </span>
                                <div>
                                  <strong>{x.name}</strong>
                                  <small>
                                    {[
                                      x.host,
                                      x.segment,
                                      x.switch_port && "Port " + x.switch_port,
                                    ]
                                      .filter(Boolean)
                                      .join(" · ") || x.kind}
                                  </small>
                                  <small>
                                    {x.success
                                      ? "Aktualisiert " + time(x.success)
                                      : "Kein erfolgreicher Abruf"}
                                  </small>
                                  {deps.map((dep) => (
                                    <small key={dep.id} className={dep.status}>
                                      ↳ {dep.name} · {labels[dep.status]}
                                    </small>
                                  ))}
                                  {x.outage && (
                                    <small className="warning">
                                      Netzreferenz ausgefallen
                                    </small>
                                  )}
                                  {x.blocked.length > 0 && (
                                    <small className="warning">
                                      Prüfen · {x.blocked.join(", ")}
                                    </small>
                                  )}
                                </div>
                              </div>
                            </td>
                            <td>{x.trade}</td>
                            <td>{x.location}</td>
                            {(
                              [
                                "network",
                                "communication",
                                "operation",
                                "signal",
                              ] as const
                            ).map((k) => (
                              <td key={k} className={"dot " + x[k]}>
                                <i
                                  title={labels[x[k]]}
                                  aria-label={labels[x[k]]}
                                />
                              </td>
                            ))}
                            <td>
                              <Badge level={x.status} />
                              {!x.checks.length && (
                                <small>Keine Prüfung eingerichtet</small>
                              )}
                              {live && <AssessmentTag a={x.assessment} />}
                            </td>
                            <td>
                              <button
                                className="plain"
                                aria-label={x.name + " bearbeiten"}
                              >
                                <ChevronRight />
                              </button>
                            </td>
                          </tr>
                        </React.Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              {!visible.length && (
                <p>
                  Keine passenden Geräte.{" "}
                  <button onClick={() => edit({ kind: "devices" })}>
                    Gerät hinzufügen
                  </button>
                </p>
              )}
            </section>
            {!full && (
              <aside className="trades">
                <section>
                  <div className="sectionTitle">
                    <h2>
                      <Bell />
                      Offene Meldungen
                    </h2>
                    <b>{alerts.length}</b>
                  </div>
                  {alerts.slice(0, 5).map((e) => incident(e, true))}
                  {!alerts.length && <p>Keine neuen Meldungen</p>}
                  <button className="link" onClick={() => navigate(3)}>
                    Zum Störungsprotokoll <ArrowRight />
                  </button>
                </section>
                <section>
                  <div className="sectionTitle">
                    <h2>
                      <Radio />
                      Gewerke
                    </h2>
                  </div>
                  {unique("trade").map((t) => {
                    const groupDs = ds.filter((x) => x.trade === t),
                      Icon = trades[t] || Server;
                    return (
                      <button
                        className="trade"
                        key={t}
                        onClick={() => {
                          reset();
                          group(t);
                        }}
                      >
                        <Icon />
                        <strong>{t}</strong>
                        <div className="grow" />
                        {groupDs.map((x) => (
                          <i
                            key={x.id}
                            className={x.status}
                            title={x.name + " · " + labels[x.status]}
                          />
                        ))}
                        <small>{groupDs.length}</small>
                      </button>
                    );
                  })}
                </section>
              </aside>
            )}
          </div>
        )}
        {(page === 11 || page === 21) && (
          <Account session={session} usersPage={page === 21} />
        )}
        {page === 11 && (
          <div className="views">
            {desktop && (
              <button onClick={() => native("preferences")}>
                Mac-Einstellungen
              </button>
            )}
            <button onClick={() => localAction("alarm")}>
              Alarme und Test
            </button>
            {session.role === "admin" && (
              <button onClick={() => navigate(21)}>Benutzerverwaltung</button>
            )}
          </div>
        )}
        {page === 16 && <MapView p={p} ds={ds} />}
        {page === 17 && <Video p={p} ds={ds} sourcesOnly />}
        {[18, 19, 20, 22, 23].includes(page) && (
          <Extras
            page={page}
            p={p}
            ds={ds}
            events={events}
            s={s}
            go={navigate}
            admin={session.role === "admin"}
            configure={() => configure(p)}
            open={(item) => edit({ kind: "devices", item })}
          />
        )}
        {page === pages.indexOf("Sicherungen") &&
          (session.role === "admin" ? (
            <Backups create={intent === "backup"} />
          ) : (
            <p>Nur für Administratoren</p>
          ))}
        {page === pages.indexOf("Diagnose") && (
          <Diagnostics admin={session.role === "admin"} />
        )}
        {page === 7 && <System pid={p.id} />}
        {page === 8 && <RadioPage p={p} ds={ds} events={events} />}
        {page === pages.indexOf("Signalwege") && <Video p={p} ds={ds} />}
        {page === pages.indexOf("Licht und Timecode") && <Show p={p} ds={ds} />}
        {page === pages.indexOf("Recording") && <Recording p={p} ds={ds} />}
        {page === pages.indexOf("Netzwerk") && <Switches p={p} ds={ds} />}
        {page === 2 && session.role === "admin" && (
          <Transfer p={p} key={"transfer-" + p.id} />
        )}
        {page === 2 && (
          <section>
            {s.productions.map((x) => (
              <div key={x.id} className="event">
                <Layers />
                <div className="grow">
                  <strong>
                    {x.name} {x.demo ? " · Demo" : ""}
                  </strong>
                  <small>
                    {s.devices.filter((y) => y.production === x.id).length}{" "}
                    Geräte
                  </small>
                </div>
                {!x.demo && (
                  <select
                    disabled={session.role !== "admin"}
                    aria-label={"Überwachung " + x.name}
                    value={x.mode}
                    onChange={(e) => {
                      const v = e.target.value;
                      if (
                        v !== "active" ||
                        confirm(
                          "Freigegebene Prüfziele dieser Produktion jetzt abfragen?",
                        )
                      )
                        request("mode/" + x.id + "?value=" + v);
                    }}
                  >
                    <option value="draft">Entwurf</option>
                    <option value="active">Aktiv</option>
                    <option value="paused">Pausiert</option>
                    <option value="archived">Archiviert</option>
                  </select>
                )}
                <button
                  disabled={session.role !== "admin"}
                  onClick={() => edit({ kind: "productions", item: x })}
                >
                  Bearbeiten
                </button>
                <button
                  onClick={() => {
                    change(x.id);
                    navigate(0);
                  }}
                >
                  Öffnen
                </button>
              </div>
            ))}
          </section>
        )}
        {page === 3 && (
          <section>
            <div className="sectionTitle">
              <h2>
                <Clock3 />
                {active.length} aktive Störungen
              </h2>
            </div>
            {session.role !== "view" && alerts.length > 0 && (
              <button
                onClick={() => {
                  if (
                    confirm(
                      "Alle angezeigten aktiven Meldungen global quittieren?",
                    )
                  )
                    request("ack-all/" + p.id, {
                      ids: alerts.map((x) => x.id),
                    });
                }}
              >
                Alle quittieren
              </button>
            )}
            {[...active, ...events.filter((e) => e.end)].map((e) =>
              incident(e),
            )}
            {older
              .filter(
                (x) =>
                  x.production === p.id && !events.some((e) => e.id === x.id),
              )
              .map((e) => incident(e))}
            {!events.length && !older.length && (
              <p>Keine aktuellen Störungen erfasst.</p>
            )}
            {!finished && s.incidents.filter((e) => e.end).length >= 1000 && (
              <button
                onClick={async () => {
                  const cursor =
                    older.at(-1)?.id ??
                    s.incidents
                      .filter((e) => e.end)
                      .slice(0, 1000)
                      .at(-1)?.id;
                  try {
                    const r = await fetch(
                      "/api/history/" + p.id + "?before=" + cursor,
                    );
                    if (!r.ok) throw Error();
                    const list: EventRow[] = await r.json();
                    more((prev) => [
                      ...prev,
                      ...list.filter((x) => !prev.some((y) => y.id === x.id)),
                    ]);
                    done(list.length < 100);
                  } catch {
                    alert("Verlauf nicht erreichbar");
                  }
                }}
              >
                Ältere Störungen laden
              </button>
            )}
          </section>
        )}
      </main>
      {settings && (
        <Configure
          p={settings}
          ds={s.devices.filter((x) => x.production === settings.id)}
          close={() => configure(undefined)}
          save={async (c) => {
            if ((await request("settings/" + settings.id, c)) !== false)
              configure(undefined);
          }}
        />
      )}
      {editor && (
        <div className="overlay">
          <form
            onSubmit={submit}
            className={editor.kind === "devices" ? "wide" : ""}
          >
            <div className="row">
              <h2 className="grow">
                {editor.kind === "devices" ? "Gerät" : "Produktion"}{" "}
                {editor.item ? "bearbeiten" : "hinzufügen"}
              </h2>
              <button type="button" onClick={() => edit(undefined)}>
                <X />
              </button>
            </div>
            <label>
              Name
              <input
                required
                maxLength={80}
                onChange={(e) => {
                  if (editor.kind !== "devices" || d) return;
                  const series = (name: string) =>
                    name
                      .trim()
                      .toLowerCase()
                      .match(/^(.+?)[ -]+\d+$/)?.[1];
                  const prefix = series(e.target.value);
                  const peers = prefix
                    ? ds.filter((x) => series(x.name) === prefix)
                    : [];
                  for (const key of ["trade", "location"] as const) {
                    const field = e.target.form?.elements.namedItem(
                      key,
                    ) as HTMLInputElement;
                    if (field.dataset.manual) continue;
                    const values = new Set(peers.map((x) => x[key]));
                    field.value =
                      values.size === 1 && !values.has("Offen")
                        ? peers[0][key]
                        : "";
                  }
                }}
                defaultValue={editor.item?.name}
                name="name"
              />
            </label>
            {editor.kind === "productions" && !editor.item && (
              <label>
                Vorlage
                <select
                  name="template"
                  onChange={(e) => {
                    const input = e.target.form?.elements.namedItem(
                      "name",
                    ) as HTMLInputElement;
                    if (!input.value && e.target.value)
                      input.value = "Karneval 2027";
                  }}
                >
                  <option value="">Leere Produktion</option>
                  <option value="karneval">Karneval 2027 · 46 Objekte</option>
                </select>
              </label>
            )}
            {editor.kind === "devices" && (
              <>
                <div className="pair">
                  <label>
                    Gewerk
                    <input
                      name="trade"
                      onChange={(e) => (e.target.dataset.manual = "yes")}
                      placeholder="Optional"
                      list="tradeList"
                      defaultValue={d?.trade}
                    />
                    <datalist id="tradeList">
                      {unique("trade").map((v) => (
                        <option key={v} value={v} />
                      ))}
                    </datalist>
                  </label>
                  <label>
                    Standort
                    <input
                      list="locationList"
                      onChange={(e) => (e.target.dataset.manual = "yes")}
                      placeholder="Optional"
                      name="location"
                      defaultValue={d?.location}
                    />
                    <datalist id="locationList">
                      {unique("location").map((v) => (
                        <option key={v} value={v} />
                      ))}
                    </datalist>
                  </label>
                </div>
                <Fields p={p} ds={ds} d={d} s={s} />
                {d && (
                  <small>
                    Letzte Prüfung ·{" "}
                    {d.checked ? time(d.checked) : "ausstehend"}
                  </small>
                )}
              </>
            )}
            <div className="row">
              {editor.item && (
                <button
                  type="button"
                  className="error"
                  onClick={async () => {
                    if (
                      confirm(
                        editor.kind === "productions"
                          ? "Produktion samt Protokoll löschen?"
                          : "Gerät löschen?",
                      ) &&
                      (await request(
                        editor.kind + "/" + editor.item!.id,
                        undefined,
                        true,
                      )) !== false
                    )
                      edit(undefined);
                  }}
                >
                  Löschen
                </button>
              )}
              <div className="grow" />
              <button className="primary">Speichern</button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <Login>{(session) => <App session={session} />}</Login>,
);

function Configure({
  p,
  ds,
  close,
  save,
}: {
  p: Production;
  ds: Device[];
  close: () => void;
  save: (c: Settings) => void;
}) {
  const [nets, set] = useState(p.settings.networks);
  return (
    <div className="overlay">
      <form
        className="wide"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          save({
            companion: String(f.get("host") || "") || null,
            companion_port: Number(f.get("port")) || null,
            timer_port: Number(f.get("timer")) || null,
            networks: nets,
          });
        }}
      >
        <div className="row">
          <h2 className="grow">Netze & Schnittstellen · {p.name}</h2>
          <button type="button" onClick={close}>
            <X />
          </button>
        </div>
        <div className="pair">
          <label>
            Companion · IPv4
            <input name="host" defaultValue={p.settings.companion || ""} />
          </label>
          <label>
            HTTP-Port
            <input
              name="port"
              type="number"
              min="1"
              max="65535"
              defaultValue={p.settings.companion_port || ""}
            />
          </label>
        </div>
        <label>
          Show-Timer · lokaler HTTP-Port
          <input
            type="number"
            name="timer"
            min="1"
            max="65535"
            defaultValue={p.settings.timer_port || ""}
          />
        </label>
        <small>
          Leere Felder deaktivieren die jeweilige Integration. Für Stream Decks
          zusätzlich den Lesetoken am Server hinterlegen.
        </small>
        {nets.map((n, i) => {
          const change = (v: Partial<Segment>) =>
            set(nets.map((x, j) => (i === j ? { ...x, ...v } : x)));
          return (
            <fieldset key={i}>
              <div className="pair">
                <label>
                  Netzwerk
                  <input
                    required
                    value={n.name}
                    onChange={(e) => change({ name: e.target.value })}
                  />
                </label>
                <label>
                  VLAN-ID
                  <input
                    type="number"
                    min="1"
                    max="4094"
                    value={n.vlan || ""}
                    onChange={(e) => change({ vlan: +e.target.value || null })}
                  />
                </label>
                <label>
                  Interface-Bezeichnung
                  <input
                    value={n.interface}
                    onChange={(e) => change({ interface: e.target.value })}
                  />
                </label>
                <label>
                  Lokale IPv4 für Ping und TCP
                  <input
                    value={n.local_ip || ""}
                    onChange={(e) =>
                      change({ local_ip: e.target.value || null })
                    }
                  />
                </label>
                <label>
                  Netzreferenz
                  <select
                    value={n.anchor || ""}
                    onChange={(e) =>
                      change({ anchor: +e.target.value || null })
                    }
                  >
                    <option value="">Keine</option>
                    {ds
                      .filter((x) => x.checks.includes("Ping"))
                      .map((x) => (
                        <option key={x.id} value={x.id}>
                          {x.name}
                        </option>
                      ))}
                  </select>
                </label>
                <label className="row">
                  <input
                    type="checkbox"
                    checked={n.routed}
                    onChange={(e) => change({ routed: e.target.checked })}
                  />
                  Geroutet
                </label>
                <button
                  type="button"
                  onClick={() => set(nets.filter((_, j) => i !== j))}
                >
                  Netz entfernen
                </button>
              </div>
            </fieldset>
          );
        })}
        <div className="row">
          <button
            type="button"
            onClick={() =>
              set([
                ...nets,
                {
                  name: "",
                  interface: "",
                  local_ip: null,
                  anchor: null,
                  routed: false,
                  vlan: null,
                },
              ])
            }
          >
            <Plus />
            Netzwerk
          </button>
          <div className="grow" />
          <button className="primary">Speichern</button>
        </div>
      </form>
    </div>
  );
}
function Fields({
  p,
  ds,
  d,
  s,
}: {
  p: Production;
  ds: Device[];
  d?: Device;
  s: State;
}) {
  const [address, setAddress] = useState(d?.host || "");
  const [checks, set] = useState(d?.checks || []);
  const protectedDevice = ["Sony", "Hisense"].includes(d?.profile || "");
  const indirect =
    protectedDevice || checks.some((x) => ["Sony", "Hisense"].includes(x));
  const others = ds.filter((x) => x.id !== d?.id);
  const options = (xs: Device[]) =>
    xs.map((x) => (
      <option key={x.id} value={x.id}>
        {x.name}
      </option>
    ));
  const current = ds.find((x) => x.id === d?.id);
  const clients = ds.flatMap(
    (x) =>
      (x.results["Show-Timer"]?.metrics.clients || []) as {
        name: string;
        id: string;
      }[],
  );
  return (
    <>
      {!indirect && !p.demo && (
        <label>
          IPv4-Adresse (optional)
          <input
            name="host"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
          />
        </label>
      )}
      {!p.demo &&
        !indirect &&
        address &&
        !checks.length &&
        s.adapters.includes("Ping") && (
          <button type="button" onClick={() => set(["Ping"])}>
            Erreichbarkeit mit Ping prüfen
          </button>
        )}
      {!p.demo && (
        <small>
          {checks.length
            ? "Prüfungen: " + checks.join(", ")
            : "Keine Prüfung eingerichtet"}
          {checks.includes("Ping") && " · Ping prüft nur die Erreichbarkeit."}
        </small>
      )}
      <details className="deviceOptions">
        <summary>Prüfungen, Meldungen und Wartung</summary>
        <label>
          Dashboard-Meldungen
          <select name="alerts" defaultValue={d?.alerts}>
            <option value="all">Warnungen und Fehler</option>
            <option value="error">Nur Fehler</option>
            <option value="off">Aus</option>
          </select>
        </label>
        <label className="row">
          <input
            type="checkbox"
            name="maintenance"
            defaultChecked={d?.maintenance}
          />
          Wartungsmodus
        </label>

        <div className="pair">
          {!indirect && (
            <label>
              TCP-Port
              <input
                name="port"
                type="number"
                min="1"
                max="65535"
                defaultValue={d?.port ?? 443}
              />
            </label>
          )}
          {p.demo && !indirect && (
            <label>
              IPv4-Adresse
              <input name="host" defaultValue={d?.host || ""} />
            </label>
          )}

          <label>
            Objekttyp
            <select name="kind" defaultValue={d?.kind}>
              {s.kinds.map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
          <label>
            Netzwerk
            <select name="segment" defaultValue={d?.segment}>
              <option value="">Ohne Zuordnung</option>
              {p.settings.networks.map((n) => (
                <option key={n.name} value={n.name}>
                  {n.name} {n.vlan && "· VLAN " + n.vlan}
                </option>
              ))}
            </select>
          </label>
          <label>
            Switch
            <select name="switch" defaultValue={d?.switch || ""}>
              <option value="">Keine Zuordnung</option>
              {options(others)}
            </select>
          </label>
          <label>
            Port am Switch
            <input name="switch_port" defaultValue={d?.switch_port} />
          </label>
        </div>
        {!p.demo && (
          <>
            <fieldset>
              <legend>Prüfungen</legend>
              <AudioFields d={d} checks={checks} />
              <VideoFields d={d} checks={checks} />
              <ShowFields d={d} checks={checks} />
              <RecordingFields d={d} checks={checks} />
              <SwitchesFields d={d} checks={checks} />
              <div className="views">
                {s.adapters
                  .filter(
                    (x) =>
                      x !== "Demo" &&
                      (!protectedDevice || x === d?.profile || x === "Modul"),
                  )
                  .map((x) => (
                    <label className="row" key={x}>
                      <input
                        name="checks"
                        type="checkbox"
                        value={x}
                        checked={checks.includes(x)}
                        onChange={(e) => {
                          set(
                            e.target.checked
                              ? [...checks, x]
                              : checks.filter((k) => k !== x),
                          );
                        }}
                      />
                      {x}
                    </label>
                  ))}
              </div>
              <small>
                {indirect
                  ? "Daten ausschließlich über Companion."
                  : "Ping und TCP liefern keinen Betriebsnachweis."}
              </small>
            </fieldset>
            <div className="pair">
              <label>
                Instanzlabel / Surface-ID / Client-ID
                <input
                  name="instance"
                  list="clients"
                  defaultValue={d?.instance}
                />
                <datalist id="clients">
                  {clients.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </datalist>
              </label>
              <label>
                Erwarteter HDMI-Eingang
                <input
                  name="expected"
                  defaultValue={d?.expected}
                  placeholder="Name oder ID"
                />
              </label>
            </div>
            <label>
              Companion-Zuordnung · Schlüssel=Variable
              <textarea
                name="variables"
                defaultValue={Object.entries(d?.variables || {})
                  .map((x) => x.join("="))
                  .join("\n")}
              />
            </label>
            <small>
              {checks.includes("Modul") &&
                "Für ein bestätigtes boolesches Signal die Zuordnung signal=Variablenname verwenden."}
              {checks.flatMap((x) => s.variables[x] || []).join(", ")}
            </small>
          </>
        )}
        <label>
          Signalquelle
          <select name="source" defaultValue={d?.source || ""}>
            <option value="">Nicht zugeordnet</option>
            {options(
              others.filter((x) =>
                ["Netzwerkstream", "Timecode-Signal"].includes(x.kind),
              ),
            )}
          </select>
        </label>
        <details>
          <summary>Abhängigkeiten · Mehrfachauswahl</summary>
          <div className="dependencies">
            {others.map((x) => (
              <label key={x.id} className="row">
                <input
                  type="checkbox"
                  name="dependencies"
                  value={x.id}
                  defaultChecked={d?.dependencies.includes(x.id)}
                />
                {x.name}
              </label>
            ))}
          </div>
        </details>
      </details>
      {current &&
        Object.entries(current.results).map(([name, r]) => (
          <details key={name}>
            <summary>
              {current.stale ? "Veraltet · " : ""}
              {name} ·{" "}
              {r.stamp
                ? new Date(r.stamp * 1000).toLocaleString("de-DE")
                : "Zeitpunkt unbekannt"}
            </summary>
            <small>
              Netz {labels[r.network]} · Kommunikation {labels[r.communication]}{" "}
              · Betrieb {labels[r.operation]} · Signal {labels[r.signal]}
            </small>
            {Object.entries(r.metrics).map(([k, v]) => (
              <p key={k}>
                {k === "clients" && Array.isArray(v) ? (
                  v.map((client) => (
                    <span className="client" key={client.id}>
                      {client.name} · {client.platform} ·{" "}
                      {client.online ? "Online" : "Offline"}
                      {client.needsReload || client.legacy
                        ? " · Neu laden"
                        : ""}
                      <small>
                        ID {client.id} ·{" "}
                        {client.requestIntervalMs != null
                          ? client.requestIntervalMs + " ms"
                          : "Intervall unbekannt"}
                      </small>
                    </span>
                  ))
                ) : (
                  <>
                    {k} ·{" "}
                    {Array.isArray(v) ? v.join(", ") : String(v ?? "Unbekannt")}
                  </>
                )}
                {k.startsWith("recording_time") ? " (Schätzung)" : ""}
              </p>
            ))}
          </details>
        ))}
    </>
  );
}
function Overview({ ds, open }: { ds: Device[]; open: (d: Device) => void }) {
  const groups: [string, Device[]][] = [
    ["Recording", ds.filter((x) => x.checks.includes("Sony"))],
    ["NDI", ds.filter((x) => x.kind === "Netzwerkstream")],
    ["Timecode", ds.filter((x) => x.kind === "Timecode-Signal")],
  ];
  return (
    <div className="overview">
      {groups
        .filter(([, xs]) => xs.length)
        .map(([title, xs]) => (
          <section key={title}>
            <h2>{title}</h2>
            {xs.map((x) => {
              const m = x.results.Sony?.metrics;
              const rec = m && x.communication === "ok" && !x.stale ? m : null;
              return (
                <button key={x.id} className="plain" onClick={() => open(x)}>
                  <i className={x.status} />
                  {x.name}
                  <div className="grow" />
                  <small>
                    {rec
                      ? String(
                          rec.recording_status || rec.recording || "Unbekannt",
                        ) +
                        " · " +
                        String(rec.recording_time || "–") +
                        " (Schätzung)"
                      : labels[x.status]}
                    {title === "NDI"
                      ? " · " +
                        ds.filter((y) => y.source === x.id).length +
                        " Ziele"
                      : ""}
                  </small>
                </button>
              );
            })}
          </section>
        ))}
    </div>
  );
}
