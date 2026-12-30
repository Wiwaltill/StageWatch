import { Overlay } from "./Overlay";
import { clientName } from "./clientName";
import { SurfaceAccess, SurfaceChoice } from "./Surfaces";
import { suggestCheck, defaultKind } from "./deviceChecks";
import { observation, failureDetail, badgeStatus } from "./observation";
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
import "./dialogs.css";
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
  "", // Reserved desktop ID 16, now part of Network.
  "Video und NDI",
  "Checklisten",
  "", // Retired page 19. Keep persisted desktop page IDs stable.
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
  auto_network?: boolean;
  network_run?: { stamp: number; added: number; notes: string[] };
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
  pendingChecks?: string[];
  dependencies: number[];
  segment: string;
  automatic_network?: string;
  ndiRoute?: {
    id: number | null;
    name: string;
    state: string;
    ambiguous: boolean;
  };
  dashboardOnline: boolean;
  timecodeLabel?: string;
  observation?: string;
  failureDetail?: string;
  switch: number | null;
  switch_port: string;
  portObserved?: boolean;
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
  | { kind: "devices"; item?: Device; draftName?: string }
  | { kind: "productions"; item?: Production };
const time = (n: number) => new Date(n * 1000).toLocaleTimeString("de-DE");
const duration = (n: number) =>
  [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
function Badge({ device }: { device: Device }) {
  return (
    <span
      className={"badge " + badgeStatus(device)}
      title={
        device.observation && device.observation !== "Online"
          ? "Teilbefund · Gesamtbetrieb nicht bestätigt"
          : undefined
      }
    >
      <i />
      {device.timecodeLabel ||
        device.observation ||
        device.failureDetail ||
        labels[device.status]}
    </span>
  );
}
function App({ session, login }: { session: Session; login: () => void }) {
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
            if (!j.role || j.name !== session.name || j.role !== session.role || j.guest !== session.guest)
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
    s?.productions.find((x) => x.id === pid) ??
    (session.remote ? s?.productions.find((x) => !x.demo && x.mode === "active") : undefined) ??
    s?.productions[0];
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
  const p = selected ?? s.productions[0];
  const timerIds = new Set(
    s.devices
      .filter((d) => d.production === p.id && d.checks.includes("Timer-Client"))
      .map((d) => d.id),
  );
  const ds = s.devices
    .filter((d) => d.production === p.id)
    .map((d) => (timerIds.has(d.id) ? { ...d, name: clientName(d.name) } : d))
    .map((d) =>
      !d.segment && d.automatic_network
        ? { ...d, segment: d.automatic_network }
        : d,
    )
    .map((d): Device =>
      live || !d.checked
        ? {
            ...d,
            timecodeLabel:
              live && p.mode === "active" ? d.timecodeLabel : undefined,
            failureDetail:
              live && p.mode === "active" ? failureDetail(d, s.now) : undefined,
            observation:
              live && p.mode === "active" ? observation(d, s.now) : undefined,
          }
        : {
            ...d,
            stale: true,
            ndiRoute: undefined,
            timecodeLabel: undefined,
            status: "stale",
            network: "unknown",
            communication: "unknown",
            operation: "unknown",
            signal: "unknown",
          },
    );
  const eventLabel = (e: EventRow) =>
    timerIds.has(e.device) ? { ...e, name: clientName(e.name) } : e;
  const events = s.incidents
    .filter((e) => e.production === p.id)
    .map(eventLabel);
  const active = events.filter((e) => !e.end);
  const unacknowledged = active.filter((e) => !e.ack);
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
    Funktechnik: (x) =>
      x.checks.includes("Sennheiser SR IEM G4") || /QLXD|Wireless/.test(x.name),
    Video: (x) => x.trade === "Video",
    Recording: (x) => x.checks.includes("Sony"),
    NDI: (x) => x.kind === "Netzwerkstream" || x.profile === "Decoder",
    Timecode: (x) => x.kind === "Timecode-Signal",
    Abhängigkeiten: (x) => !!(x.blocked.length || x.outage),
  };
  // Keep the template host as a dependency for local applications.
  const inventory = ds.filter(
    (d) =>
      !(
        p.mode === "active" &&
        p.settings.timer_port &&
        !d.instance &&
        d.trade === "Show-Timer-Clients" &&
        d.kind === "Anwendungsclient" &&
        /^Show Timer · (iPad [123]|Apple TV)$/.test(d.name) &&
        d.checks.length === 1 &&
        d.checks[0] === "Timer-Client" &&
        !d.maintenance
      ) &&
      !(
        d.kind === "Rechner" &&
        d.name === "Haupt-MacBook" &&
        d.trade === "Show-Control" &&
        !d.host &&
        d.checks.every((c) => c === "Ping") &&
        !d.maintenance
      ),
  );
  const visible = inventory.filter(
    (d) =>
      views[view](d) &&
      (!filter || badgeStatus(d) === filter) &&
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
    if (editor.kind === "devices" && editor.item) {
      if (
        Number(data.switch) !== (editor.item.switch || 0) ||
        String(data.switch_port || "") !== editor.item.switch_port
      ) {
        options.autoPort = "0";
      } else if (editor.item.portObserved) options.autoPort = "1";
    }
    delete options.maSysmon;
    if (!options.lightAgent) delete options.lightAgent;
    else if (!form.has("opt.listen_ip")) delete options.listen_ip;
    if (!options.discoveryMac) delete options.discoveryMac;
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
            port: Number(data.port || editor.item?.port || 443),
            instance: data.instance ?? editor.item?.instance ?? "",
            expected: data.expected ?? editor.item?.expected ?? "",
            host: data.host || null,
            // Never save a transient network label with the device.
            segment: s?.devices.find((x) => x.id === id)?.segment || "",
            checks: p.demo ? ["Demo"] : form.getAll("checks"),
            dependencies: form.getAll("dependencies").map(Number),
            switch: Number(data.switch) || null,
            source: Number(data.source) || null,
            variables: form.has("variables")
              ? Object.fromEntries(mappings)
              : editor.item?.variables || {},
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
            onClick={(event) => { if (event.detail <= 1) request("ack/" + e.id); }}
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
  const originalName =
    d && timerIds.has(d.id)
      ? s.devices.find((x) => x.id === d.id)?.name
      : editor?.item?.name;
  return (
    <>
      <Navigation
        login={session.guest ? login : undefined}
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
            {page !== 0 && (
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
            )}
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
            inventory={inventory}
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
            ds={inventory}
            s={s}
            events={events}
            live={live}
            open={(item: Device) => edit({ kind: "devices", item })}
            go={navigate}
            minutes={prefs.dashboardMinutes}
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
                devices={live ? inventory : []}
                automatic={!!p.auto_network}
                last={p.network_run}
                show={phase?.base === 3}
                toggle={(value) =>
                  request("discovery/" + p.id + "?active=" + value, {})
                }
                run={async () => {
                  const report = await request("auto-setup/" + p.id, {});
                  if (!report) return false;
                  const hidden = new Set(
                    ds.filter((d) => !inventory.includes(d)).map((d) => d.id),
                  );
                  return {
                    ...report,
                    rows: report.rows.filter(
                      (row: { id: number; changed: boolean }) =>
                        row.changed || !hidden.has(row.id),
                    ),
                  };
                }}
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
                  <Badge device={x} />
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
                    ? " · " + inventory.filter(views[k]).length
                    : ""}
                </button>
              ))}
              <div className="grow" />
              {!p.demo && session.role === "admin" && (
                <button onClick={() => configure(p)}>
                  <Network />
                  Companion und Show-Timer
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
                    {visible.length} / {inventory.length}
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
                  <option value="observed">Teilbefund</option>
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
                                    <small
                                      key={dep.id}
                                      className={badgeStatus(dep)}
                                    >
                                      ↳ {dep.name} ·{" "}
                                      {dep.observation ||
                                        dep.failureDetail ||
                                        labels[dep.status]}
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
                              <Badge device={x} />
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
                            className={badgeStatus(x)}
                            title={
                              x.name +
                              " · " +
                              (x.observation ||
                                x.failureDetail ||
                                labels[x.status])
                            }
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
        {page === 11 && (
          <div className="systemLayout">
            <Account session={session} usersPage={false} />
            <section>
              <h2>Schnellzugriff</h2>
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
                  <button onClick={() => navigate(21)}>
                    Benutzerverwaltung
                  </button>
                )}
              </div>
            </section>
          </div>
        )}
        {page === 21 && (
          <div className="systemLayout">
            <Account session={session} usersPage />
          </div>
        )}
        {page === 17 && <Video p={p} ds={ds} sourcesOnly />}
        {[18, 20, 22, 23].includes(page) && (
          <Extras
            local={session.local}
            page={page}
            p={p}
            ds={page === 20 ? inventory : ds}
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
          <section className="productionList">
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
          <section className="incidentList">
            <div className="sectionTitle">
              <h2>
                <Clock3 />
                {active.length} aktive Störungen
              </h2>
            </div>
            {session.role !== "view" && live && unacknowledged.length > 0 && (
              <button
                onClick={() => {
                  if (
                    confirm(
                      `Alle offenen Meldungen in „${p.name}“ quittieren (${unacknowledged.length}), einschließlich Informationen und Folgefehlern?`,
                    )
                  )
                    request("ack-all/" + p.id, {
                      ids: unacknowledged.map((x) => x.id),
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
              .map(eventLabel)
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
          local={session.local && session.role === "admin"}
          p={settings}
          close={() => configure(undefined)}
          save={async (c) => {
            if ((await request("settings/" + settings.id, c)) !== false)
              configure(undefined);
          }}
        />
      )}
      {editor && (
        <Overlay close={() => edit(undefined)}>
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
                  if (editor.kind !== "devices") return;
                  edit({ ...editor, draftName: e.target.value });
                  if (d) return;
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
                defaultValue={originalName}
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
                <Fields
                  canPair={session.local && session.role === "admin"}
                  scanArt={
                    session.local &&
                    session.role === "admin" &&
                    p.mode === "active"
                      ? () => request("signals/" + p.id + "?art=true", {})
                      : undefined
                  }
                  scan={
                    session.local &&
                    session.role === "admin" &&
                    p.mode === "active"
                      ? () => request("signals/" + p.id, {})
                      : undefined
                  }
                  name={editor.draftName ?? originalName ?? ""}
                  p={p}
                  ds={ds}
                  d={d}
                  s={s}
                />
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
        </Overlay>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <Login>{(session, login) => <App key={session.guest ? "guest" : "user"} session={session} login={login} />}</Login>,
);

function Configure({
  local,
  p,
  close,
  save,
}: {
  p: Production;
  close: () => void;
  local: boolean;
  save: (c: Settings) => void;
}) {
  return (
    <Overlay close={close}>
      <form
        className="wide connections"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          save({
            companion: String(f.get("host") || "") || null,
            companion_port: Number(f.get("port")) || null,
            timer_port: Number(f.get("timer")) || null,
            networks: p.settings.networks,
          });
        }}
      >
        <div className="row">
          <h2 className="grow">Companion und Show-Timer · {p.name}</h2>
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
        </div>
        <small>
          StageWatch übernimmt die Show-Timer-Displays alle 15 Sekunden
          außerhalb der Show. Getrennte Displays bleiben als offline sichtbar.
        </small>
        <small>Leere Felder deaktivieren die jeweilige Integration.</small>
        {local && <SurfaceAccess p={p} />}
        <div className="row">
          <div className="grow" />
          <button className="primary">Speichern</button>
        </div>
      </form>
    </Overlay>
  );
}
function LightPair({ id }: { id: number }) {
  type PairState = {
    status: "loading" | "idle" | "waiting" | "compare" | "paired" | "missing" | "expired";
    code?: string;
    ready?: boolean;
    session?: string;
    remaining?: number;
  };
  const [pair, setPair] = useState<PairState>({status: "loading"});
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [remove, setRemove] = useState(false);
  const live = pair.status === "waiting" || pair.status === "compare";
  async function change(action: "status" | "start" | "confirm" | "cancel" | "remove", signal?: AbortSignal) {
    if (action !== "status") setBusy(true);
    try {
      const result = await fetch(`/api/light-pair/${id}/${action}`, {
        method: "POST", signal, headers: {"Content-Type": "application/json"},
        body: JSON.stringify({session: pair.session}),
      });
      const data = await result.json();
      if (signal?.aborted) return;
      if (!result.ok) setNote(data.detail || "Kopplung fehlgeschlagen.");
      else {
        setPair(data);
        setRemove(false);
        setNote("");
      }
    } catch {
      if (!signal?.aborted) setNote("Lokaler Server nicht erreichbar.");
    } finally { if (action !== "status") setBusy(false); }
  }
  useEffect(() => {
    if (busy || (!live && pair.status !== "loading")) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => change("status", controller.signal),
      pair.status === "loading" && !note ? 0 : 1000);
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [pair, busy, note]);
  return <div style={{gridColumn:"1 / -1"}}>
    {(pair.status === "paired" || pair.status === "missing") ? <>
      <p>{pair.status === "paired" ? "IP-Automatik · Gekoppelt" : "Lokaler Schlüssel fehlt"}</p>
      {remove ? <>
        <p>Die automatische Adresserkennung endet. Für eine neue Kopplung brauchst du beide Macs.</p>
        <button type="button" disabled={busy} onClick={() => change("remove")}>Jetzt lösen</button>
        <button type="button" onClick={() => setRemove(false)}>Behalten</button>
      </> : <button type="button" onClick={() => setRemove(true)}>Kopplung lösen</button>}
    </> : live ? <>
      {pair.code ? <>
        <strong style={{fontSize:"1.6rem",letterSpacing:"0.15em"}}>{pair.code}</strong>
        <p>Nur bei identischem Code zuerst am Licht-Mac und dann hier bestätigen.</p>
        <button type="button" disabled={!pair.ready || busy} onClick={() => change("confirm")}>Code stimmt überein</button>
      </> : <p>Am Licht-Mac im Agenten die Haupt-Mac-IP eintragen und „IP-Automatik koppeln“ wählen.</p>}
      <button type="button" disabled={busy} onClick={() => change("cancel")}>Abbrechen</button>
      <small> Noch {pair.remaining} s</small>
    </> : pair.status !== "loading" && <>
      <p>{pair.status === "expired" ? "Vergleich beendet. " : ""}Neue Kopplung · Agent ab 0.7</p>
      <button type="button" disabled={busy} onClick={() => change("start")}>Codevergleich starten</button>
    </>}
    {note && <p role="status">{note}</p>}
  </div>;
}

function Fields({
  canPair,
  scanArt,
  scan,
  name,
  p,
  ds,
  d,
  s,
}: {
  p: Production;
  canPair: boolean;
  scanArt?: () => Promise<
    | false
    | {
        hits: { label: string; host: string; local: string; source: string }[];
        notes: string[];
      }
  >;
  scan?: () => Promise<false | { ndi: string[] }>;
  name: string;
  ds: Device[];
  d?: Device;
  s: State;
}) {
  const [artHits, setArtHits] = useState<
    { label: string; host: string; local: string; source: string }[]
  >([]);
  const [artNote, setArtNote] = useState("");
  const [ndiList, setNdiList] = useState<string[]>();
  const [ndiName, setNdiName] = useState(d?.options.ndiName || "");
  const [scanning, setScanning] = useState(false);
  const [address, setAddress] = useState(d?.host || "");
  const [manualReceiver, setManualReceiver] = useState(false);
  const [lightAgent, setLightAgent] = useState(d?.options.lightAgent === "1");
  const [switchOptions, showSwitchOptions] = useState(false);
  const [manual, setManual] = useState<string[]>();
  const [via, setVia] = useState(d?.options.decoderVia || "api");
  const [kind, setKind] = useState(d?.kind);
  const suggested = suggestCheck(name, address, d);
  const saved = d?.checks.length ? d.checks : undefined;
  const automatic =
    suggested && s.adapters.includes(suggested)
      ? via === "api" && ["Magewell", "BirdDog", "M4250"].includes(suggested)
        ? [suggested, "Ping"]
        : [suggested]
      : [];
  const checks = p.demo ? ["Demo"] : (manual ?? saved ?? automatic);
  const has = (...keys: string[]) => checks.some((x) => keys.includes(x));
  const protectedProfile = ["Sony", "Hisense"].includes(d?.profile || "")
    ? d?.profile
    : !saved &&
        ["Sony", "Hisense"].includes(suggested) &&
        !manual?.some((x) => !["Sony", "Hisense", "Modul"].includes(x))
      ? suggested
      : undefined;
  const indirect = !!protectedProfile || has("Sony", "Hisense");
  const decoder = has("BirdDog", "Magewell");
  const companion = has("Modul", "Sony", "Hisense");
  const needsInstance =
    companion ||
    has("Oberfläche", "Timer-Client") ||
    (decoder && via === "companion");
  const linkedAgent = checks.length === 1 && has("Agent · grandMA3", "Agent · DMX-Key") &&
    d?.dependencies.length === 1 && ds.some((parent) =>
      parent.id === d.dependencies[0] && parent.options.lightAgent === "1" &&
      parent.host === d.host && parent.options.listen_ip === d.options.listen_ip);
  const network =
    !indirect &&
    !(d?.kind === "Netzwerkstream" && !checks.length) &&
    (!checks.length ||
      has(
        "Ping",
        "TCP",
        "ATEM",
        "ATEM ISO",
        "M4250",
        "Sennheiser SR IEM G4",
        "Shure QLXD4",
        "Midas M32R",
        "QLab OSC",
        "ArtTimeCode",
        "grandMA3 OSC",
        "Agent · grandMA3",
        "Agent · DMX-Key",
      ) ||
      (decoder && via !== "companion"));
  const objectKind = has("Mac-Prozess")
    ? "Lokale Anwendung"
    : (kind ?? (/^(MacBook Licht|Licht-Mac)$/i.test(name.trim()) ? "Rechner" : defaultKind(checks)));
  const [linkedSwitch, setSwitch] = useState(String(d?.switch || ""));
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
      {!p.demo && (
        <>
          <section className="checkChoice">
            <strong>
              {manual ? "Manuell" : saved ? "Eingerichtet" : "Automatisch"} ·{" "}
              {checks.join(", ") || "Keine Prüfung"}
            </strong>
            {checks.map((x) => (
              <input type="hidden" name="checks" value={x} key={x} />
            ))}
            {!checks.length && !manual && (
              <small>
                Modell im Namen angeben oder eine Prüfung auswählen.
              </small>
            )}
            {has("Ping") && (
              <small>Ping bestätigt nur die Erreichbarkeit.</small>
            )}
            {indirect && (
              <small>Nur über Companion. Keine direkte Geräteabfrage.</small>
            )}
            <details className="manualChecks">
              <summary>Manuell auswählen</summary>
              <div className="checkGrid">
                {s.adapters
                  .filter(
                    (x) =>
                      x !== "Demo" &&
                      (!protectedProfile ||
                        x === protectedProfile ||
                        x === "Modul" ||
                        checks.includes(x)),
                  )
                  .map((x) => (
                    <label className="row" key={x}>
                      <input
                        disabled={
                          !checks.includes(x) &&
                          (indirect
                            ? !["Sony", "Hisense", "Modul"].includes(x)
                            : ["Sony", "Hisense"].includes(x) &&
                              checks.some((k) => k !== "Modul"))
                        }
                        type="checkbox"
                        value={x}
                        checked={checks.includes(x)}
                        onChange={(e) => {
                          setManual(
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

              {manual && (
                <button type="button" onClick={() => setManual(undefined)}>
                  {saved
                    ? "Gespeicherte Auswahl wiederherstellen"
                    : "Automatik verwenden"}
                </button>
              )}
            </details>
          </section>
          {(objectKind === "Netzwerkstream" || has("NDI-Quelle")) && (
            <>
              <label>
                NDI-Sender
                <select
                  name="opt.ndiName"
                  value={ndiName}
                  onChange={(e) => {
                    setNdiName(e.target.value);
                    const rest = checks.filter((x) => x !== "NDI-Quelle");
                    setManual(e.target.value ? [...rest, "NDI-Quelle"] : rest);
                  }}
                >
                  <option value="">Keine Zuordnung</option>
                  {[...new Set([ndiName, ...(ndiList || [])])]
                    .filter(Boolean)
                    .map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                </select>
              </label>
              {scan && (
                <button
                  type="button"
                  disabled={scanning}
                  onClick={async () => {
                    setScanning(true);
                    try {
                      const result = await scan();
                      if (result) setNdiList(result.ndi);
                    } finally {
                      setScanning(false);
                    }
                  }}
                >
                  {scanning ? "Suche läuft …" : "NDI-Sender suchen"}
                </button>
              )}
              <small>
                {ndiList?.length === 0
                  ? "Keine eindeutigen Sender gefunden. "
                  : ""}
                Nur Bonjour-Ankündigungen, kein zusätzlicher Videostream.
              </small>
            </>
          )}
          {scanArt && has("ArtTimeCode") && (
            <>
              <button
                type="button"
                disabled={scanning}
                onClick={async () => {
                  setScanning(true);
                  setArtHits([]);
                  setArtNote("");
                  try {
                    const r = await scanArt();
                    if (r) {
                      setArtHits(r.hits);
                      setArtNote(r.notes.join(" · "));
                    }
                  } finally {
                    setScanning(false);
                  }
                }}
              >
                {scanning ? "Empfange …" : "Art-Net-Timecode suchen"}
              </button>
              {artNote && <small>{artNote}</small>}
              {artHits.map((x) => (
                <button
                  type="button"
                  key={x.label}
                  onClick={(e) => {
                    const form = e.currentTarget.form!;
                    setAddress(x.host);
                    (
                      form.elements.namedItem(
                        "opt.listen_ip",
                      ) as HTMLInputElement
                    ).value = x.local;
                    (
                      form.elements.namedItem(
                        "opt.art_stream",
                      ) as HTMLInputElement
                    ).value = x.source;
                  }}
                >
                  {x.label} übernehmen
                </button>
              ))}
            </>
          )}
          {network && /^Elgato Network Dock\b/i.test(name) ? (
            <details>
              <summary>Direkte Netzwerkprüfung (optional)</summary>
              <small>
                Companion meldet nur das Stream Deck. Für eine eigene
                Erreichbarkeitsprüfung des Docks die Dock-IP eintragen.
              </small>
              <label>
                IPv4-Adresse
                <input
                  name="host"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                />
              </label>
            </details>
          ) : linkedAgent ? (
            <>
              <input type="hidden" name="host" value={d?.host || ""} />
              <small>Sender und Empfangsadresse am verknüpften Licht-Mac ändern.</small>
            </>
          ) : network ? (
            <label>
              {has("ArtTimeCode", "grandMA3 OSC", "Agent · grandMA3", "Agent · DMX-Key")
                ? "IPv4-Adresse des Senders"
                : "IPv4-Adresse"}
              <input
                name="host"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </label>
          ) : (
            !indirect &&
            d?.host && <input type="hidden" name="host" value={d.host} />
          )}
          {has("TCP") && (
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

          {has("Oberfläche") && (
            <SurfaceChoice p={p} initial={d?.instance || ""} local={!!scan} />
          )}
          {needsInstance && !has("Oberfläche") && (
            <label>
              {has("Timer-Client")
                ? "Show-Timer · Client-ID"
                : has("Oberfläche")
                  ? "Companion · Surface-ID"
                  : "Companion · Instanzlabel"}
              <input
                name="instance"
                key={
                  has("Timer-Client")
                    ? "timer"
                    : has("Oberfläche")
                      ? "surface"
                      : "module"
                }
                list={has("Timer-Client") ? "clients" : undefined}
                defaultValue={d?.instance}
              />
              <datalist id="clients">
                {clients.map((x) => (
                  <option key={x.id} value={x.id}>
                    {clientName(x.name || x.id)}
                  </option>
                ))}
              </datalist>
            </label>
          )}
          {has("Hisense") && (
            <label>
              Erwarteter HDMI-Eingang
              <input
                name="expected"
                defaultValue={d?.expected}
                placeholder="Name oder ID"
              />
            </label>
          )}
          <input type="hidden" name="opt.lightAgent" value={objectKind === "Rechner" && lightAgent ? "1" : ""} />
          {objectKind === "Rechner" && (
            <fieldset>
              <legend>StageWatch Agent</legend>
              <label className="row">
                <input type="checkbox" checked={lightAgent}
                  onChange={(e) => setLightAgent(e.target.checked)} />
                grandMA3 und DMX-Key automatisch verknüpfen
              </label>
              {canPair && lightAgent && !p.demo && d?.options.lightAgent === "1" &&
                <LightPair key={d.id} id={d.id} />}
            </fieldset>
          )}
          <div className="adapterFields">
            <AudioFields d={d} checks={checks} />
            <VideoFields d={d} checks={checks} via={via} onVia={setVia} />
            <ShowFields linkedAgent={linkedAgent} d={d} checks={checks} local={!!scan && address === d?.host} />
            <RecordingFields d={d} checks={checks} />
          </div>
        </>
      )}
      <details className="deviceOptions">
        <summary>Meldungen, Wartung und weitere Optionen</summary>
        <div className="optionFields">
          {!p.demo && objectKind === "Rechner" && lightAgent && (
            <div>
              <label className="row">
                <input type="checkbox" checked={manualReceiver}
                  onChange={e => setManualReceiver(e.target.checked)} />
                Empfangsadresse für den Licht-Agenten manuell festlegen
              </label>
              {manualReceiver && <label>
                Lokale IPv4 des Haupt-Macs
                <input name="opt.listen_ip" required defaultValue={d?.options.listen_ip || ""} />
              </label>}
            </div>
          )}
          {!p.demo &&
            network &&
            (!d || ["Netzwerkgerät", "Rechner"].includes(d.kind)) && (
              <label>
                MAC-Adresse für die Netzsuche (optional)
                <input
                  name="opt.discoveryMac"
                  defaultValue={d?.options.discoveryMac || ""}
                  placeholder="00:11:22:33:44:55"
                  pattern="([a-fA-F0-9]{2}[:\-]){5}[a-fA-F0-9]{2}"
                  maxLength={17}
                />
                <small>
                  Bei aktiver Netzsuche folgt die IP-Adresse eindeutigen MAC-Treffern
                  für unterstützte Netzwerkgeräte. Leeren beendet die Bindung.
                </small>
              </label>
            )}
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
            {Boolean(p.demo) && !indirect && (
              <label>
                IPv4-Adresse
                <input name="host" defaultValue={d?.host || ""} />
              </label>
            )}

            <label hidden={has("Mac-Prozess")}>
              Objekttyp
              <select
                name="kind"
                value={objectKind}
                onChange={(e) => setKind(e.target.value)}
              >
                {s.kinds.map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label hidden={!network && !linkedSwitch}>
              Switch
              <select
                name="switch"
                value={linkedSwitch}
                onChange={(e) => setSwitch(e.target.value)}
              >
                <option value="">Keine Zuordnung</option>
                {options(others)}
              </select>
            </label>
            <label hidden={!linkedSwitch}>
              Port am Switch
              <input name="switch_port" defaultValue={d?.switch_port} />
            </label>
          </div>

          {companion && (
            <>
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
          <label
            hidden={
              !decoder &&
              !d?.source &&
              !has("ATEM", "ATEM ISO", "NDI-Multiview")
            }
          >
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
          {!p.demo && has("M4250") && (
            <details onToggle={(event) => {
              if (event.currentTarget.open) showSwitchOptions(true);
            }}>
              <summary>Erweiterte Switch-Einstellungen</summary>
              {switchOptions && (
                <div className="adapterFields">
                  <SwitchesFields d={d} checks={checks} />
                </div>
              )}
            </details>
          )}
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
        </div>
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
                      {clientName(client.name || client.code || client.id)} ·{" "}
                      {client.platform} · {client.online ? "Online" : "Offline"}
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
                  <i className={badgeStatus(x)} />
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
                      : x.observation || x.failureDetail || labels[x.status]}
                    {title === "NDI"
                      ? " · " +
                        ds.filter((y) => y.ndiRoute?.id === x.id).length +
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
