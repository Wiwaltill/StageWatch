import { lastTimecode, type Frame } from "./lastTimecode";
import { desktop, native } from "./Desktop";
import React, { useEffect, useState } from "react";
import {
  Activity,
  Layers,
  Bell,
  TriangleAlert,
  CircleDot,
  Clock3,
  Cpu,
  Monitor,
  Database,
  ArrowLeftRight,
  Network,
  Radio,
  AudioLines,
  Waypoints,
  CheckSquare,
  Timer,
  Server,
  Gauge,
  Lock,
  LockOpen,
  Settings2,
  Plus,
  ChevronLeft,
  ChevronRight,
  Trash2,
  Check,
  X,
  Copy,
} from "lucide-react";
import type { Device, Production, State, EventRow } from "./main";
import "./widgets.css";

const icons = {
  Gesamtstatus: Activity,
  Betriebsphase: Layers,
  "Aktive Störungen": Bell,
  "Kritische Fehler": TriangleAlert,
  Recording: CircleDot,
  Timecode: Clock3,
  CPU: Cpu,
  GPU: Monitor,
  Arbeitsspeicher: Database,
  Netzwerkdurchsatz: ArrowLeftRight,
  Switchstatus: Network,
  Funkübersicht: Radio,
  Gewerk: AudioLines,
  Signalwege: Waypoints,
  Systemcheck: CheckSquare,
  "Show-Timer": Timer,
  Gerät: Server,
  Messwert: Gauge,
};
type Kind = keyof typeof icons;
type Widget = { kind: Kind; target: string; size: number };
type Layout = { name: string; widgets: Widget[] };
type Settings = { active: string; layouts: Layout[]; locked: boolean };
type Data = { settings: Settings; revision: string };
type Props = {
  p: Production;
  ds: Device[];
  s: State;
  events: EventRow[];
  monitor: boolean;
  admin: boolean;
  live?: boolean;
  tools: boolean;
  selected: string;
  choose: (x: string) => void;
  lockRequested: boolean;
  editRequested: boolean;
  visible: boolean;
  handled: () => void;
  onConfigured?: (yes: boolean) => void;
};
type Readout = { value: string | number; detail: string; level?: string };
const labels: Record<string, string> = {
  ok: "Funktionsfähig",
  error: "Fehler",
  warning: "Warnung",
  maintenance: "Wartung",
  stale: "Veraltet",
  unknown: "Unbekannt",
  unconfigured: "Offen",
};
const clock = (stamp: number) =>
  new Date(stamp * 1000).toLocaleTimeString("de-DE");
const formatted = (v: unknown) =>
  typeof v === "number"
    ? v.toLocaleString("de-DE", { maximumFractionDigits: 2 })
    : String(v);
const valid = (v: unknown) =>
  ["number", "boolean", "string"].includes(typeof v) &&
  !["", "undefined", "null", "unknown"].includes(String(v));
function fresh(d: Device, c: string, now: number) {
  const r = d.results[c];
  return !d.stale &&
    !d.maintenance &&
    r &&
    r.communication === "ok" &&
    r.stamp <= now &&
    now - r.stamp <= 30
    ? r
    : undefined;
}
function general(ds: Device[]): Readout {
  const errors = ds.filter((d) => d.status === "error");
  const warnings = ds.filter((d) => d.status === "warning");
  const ok = ds.filter((d) => d.status === "ok");
  const missing = ds.length - ok.length - errors.length - warnings.length;
  return {
    value: ok.length + " / " + ds.length,
    detail:
      "Funktionsfähig · " +
      errors.length +
      " Fehler · " +
      warnings.length +
      " Warnungen · " +
      missing +
      " weitere",
    level: errors.length
      ? "error"
      : warnings.length
        ? "warning"
        : ok.length === ds.length && ds.length
          ? "ok"
          : "unknown",
  };
}
function display(w: Widget, { p, ds, s, events, live = true }: Props): Readout {
  const none = (detail = "Keine aktuelle Messung") => ({
    value: "–",
    detail,
    level: "unknown",
  });
  const now = s.now;
  const [id, key] = w.target.split(":");
  const target = ds.find((x) => x.id === Number(id));
  const checked = (...kinds: string[]) =>
    ds.filter((d) => d.checks.some((c) => kinds.includes(c)));
  const op = p.ops;
  if (!live) return none("Serververbindung unterbrochen");
  switch (w.kind) {
    case "Gesamtstatus":
      return general(ds);
    case "Betriebsphase": {
      const phase = op.plan.phases.find((x) => x.id === op.active);
      return {
        value: phase?.name ?? "–",
        detail: op.since ? "Seit " + clock(op.since) : "Aktuelle Phase",
      };
    }
    case "Aktive Störungen":
    case "Kritische Fehler": {
      const list = events.filter(
        (e) =>
          !e.end && (w.kind === "Aktive Störungen" || e.level === "critical"),
      );
      return {
        value: list.length,
        detail: list.length
          ? list.filter((e) => !e.ack).length + " unquittiert · " + list[0].name
          : "Keine offenen Meldungen",
        level: list.some((e) => ["critical", "error"].includes(e.level))
          ? "error"
          : list.length
            ? "warning"
            : "unknown",
      };
    }
    case "Recording": {
      const required = ds.filter((d) =>
        d.assessment.rules.some((x) => x.key === "rec"),
      );
      const active = required.filter((d) =>
        ["Sony", "ATEM ISO", "Demo"].some((c) => {
          const m = fresh(d, c, now)?.metrics;
          return (
            m?.recording === "true" &&
            m.recording_pending !== "true" &&
            (c !== "Sony" || m.connected === "true")
          );
        }),
      );
      return required.length
        ? {
            value: active.length + " / " + required.length,
            detail: "REC bestätigt · laut Phase",
            level: active.length === required.length ? "ok" : "warning",
          }
        : none("Keine Aufnahme vorgeschrieben");
    }
    case "Timecode": {
      const candidates = checked("ArtTimeCode", "MIDI-Timecode");
      const stopped: Frame[] = [];
      for (const d of candidates)
        for (const c of ["ArtTimeCode", "MIDI-Timecode"]) {
          const sample = d.results[c];
          if (sample && sample.stamp <= now && now - sample.stamp <= 30)
            stopped.push({ id: d.id, name: c, metrics: sample.metrics });
          const r = fresh(d, c, now);
          if (r?.metrics.timecode && r.signal === "ok" && !r.metrics.Hinweis)
            return {
              value: String(r.metrics.timecode),
              detail: d.name + " · Messung " + clock(r.stamp),
              level: r.metrics.running === "false" ? "warning" : undefined,
            };
        }
      const held =
        p.mode === "active" && !p.demo
          ? lastTimecode(stopped, candidates, now)
          : undefined;
      return held ?? none("Kein bestätigter Timecode");
    }
    case "CPU":
    case "GPU":
    case "Arbeitsspeicher":
    case "Netzwerkdurchsatz": {
      const m = (s as State & { system?: Record<string, number | null> })
        .system;
      if (!m?.stamp || now - m.stamp > 15 || now < m.stamp)
        return none("Keine aktuelle Systemmessung");
      if (w.kind === "Netzwerkdurchsatz") {
        const rate = (v: number | null) => (v == null ? "–" : formatted(v));
        return m.rx != null || m.tx != null
          ? {
              value: "↓ " + rate(m.rx) + "  ↑ " + rate(m.tx),
              detail: "Mac · Mbit/s · " + clock(m.stamp),
            }
          : none("Keine Schnittstellenmessung");
      }
      const value =
        m[w.kind === "CPU" ? "cpu" : w.kind === "GPU" ? "gpu" : "ram"];
      return value != null
        ? { value: formatted(value) + " %", detail: "Mac · " + clock(m.stamp) }
        : none("Sensor nicht verfügbar");
    }
    case "Switchstatus": {
      const all = checked("M4250");
      const current = all
        .map((d) => fresh(d, "M4250", now))
        .filter((r) => !!r && !r.metrics.Hinweis);
      const losses = current.flatMap((r) =>
        Array.isArray(r?.metrics.linkLoss) ? r.metrics.linkLoss : [],
      );
      return all.length
        ? {
            value: current.length + " / " + all.length,
            detail:
              "SNMP aktuell · " + losses.length + " Pflichtports ausgefallen",
            level: losses.length
              ? "error"
              : current.length < all.length
                ? "warning"
                : undefined,
          }
        : none("Keine Switchprüfung");
    }
    case "Funkübersicht": {
      const all = checked("Shure QLXD4");
      const current = all.flatMap((d) => {
        const r = fresh(d, "Shure QLXD4", now);
        return r ? [r.metrics] : [];
      });
      const bars = current.flatMap((m) =>
        typeof m.battery_bars === "number" ? [m.battery_bars] : [],
      );
      return all.length
        ? {
            value: current.length + " / " + all.length,
            detail:
              "QLX-D verbunden" +
              (bars.length
                ? " · niedrigster Akku " + Math.min(...bars) + "/5"
                : " · Akkus ungeprüft"),
            level: current.length < all.length ? "warning" : undefined,
          }
        : none("Keine Funkprüfung");
    }
    case "Gewerk":
      return general(ds.filter((d) => d.trade === w.target));
    case "Signalwege": {
      const all = checked("Magewell", "BirdDog");
      const input = all.filter((d) =>
        ["Magewell", "BirdDog"].some((c) => fresh(d, c, now)?.signal === "ok"),
      );
      const errors = all.filter((d) => d.status === "error").length;
      return all.length
        ? {
            value: input.length + " / " + all.length,
            detail: "Eingangsdaten · " + errors + " Decoderfehler",
            level: errors ? "error" : undefined,
          }
        : none("Keine Decoderprüfung");
    }
    case "Systemcheck": {
      const run = op.history[0];
      if (!run) return none("Noch kein Systemcheck");
      return {
        value: run.finished ? run.summary : "In Prüfung",
        detail:
          run.target +
          " · " +
          (run.finished
            ? clock(run.finished)
            : op.openManual + " manuell offen"),
      };
    }
    case "Show-Timer": {
      for (const d of checked("Show-Timer")) {
        const r = fresh(d, "Show-Timer", now);
        const clients = r?.metrics.clients;
        if (Array.isArray(clients))
          return {
            value:
              clients.filter((c) => c.online === true).length +
              " / " +
              clients.length,
            detail: "Clients online · " + d.name,
          };
      }
      return none("Kein aktueller Timer-Status");
    }
    case "Gerät": {
      if (!target) return none("Gerät fehlt");
      return {
        value: labels[target.status] || "Unbekannt",
        detail:
          target.assessment.state +
          (target.checked ? " · " + clock(target.checked) : ""),
        level: target.status,
      };
    }
    case "Messwert": {
      if (!target) return none("Gerät fehlt");
      const results = Object.keys(target.results).flatMap((c) => {
        const r = fresh(target, c, now);
        return r && valid(r.metrics[key]) ? [r] : [];
      });
      if (results.length !== 1)
        return none(
          results.length
            ? "Mehrdeutige Messung"
            : target.name + " · Messung fehlt",
        );
      const m = results[0].metrics;
      return {
        value: formatted(m[key]),
        detail:
          target.name +
          " · " +
          clock(results[0].stamp) +
          (m.Zeitbasis === "Schätzung" && key.startsWith("recording_time")
            ? " · geschätzt"
            : ""),
      };
    }
  }
}

function Add({ ds, insert }: { ds: Device[]; insert: (w: Widget) => void }) {
  const [kind, pick] = useState<Kind>("Gesamtstatus");
  const [id, choose] = useState("");
  const [metric, select] = useState("");
  const [trade, group] = useState("");
  const device = ds.find((x) => String(x.id) === id);
  const keys = device
    ? [
        ...new Set([
          ...device.metrics,
          ...Object.values(device.results).flatMap((r) =>
            Object.entries(r.metrics)
              .filter(([, v]) => valid(v))
              .map(([k]) => k),
          ),
        ]),
      ]
        .filter((x) => /^[^:]{1,125}$/.test(x))
        .sort()
    : [];
  const needsDevice = ["Gerät", "Messwert"].includes(kind);
  const target =
    kind === "Gewerk"
      ? trade
      : kind === "Messwert"
        ? id + ":" + metric
        : kind === "Gerät"
          ? id
          : "";
  const missing =
    (needsDevice && !device) ||
    (kind === "Messwert" && !keys.includes(metric)) ||
    (kind === "Gewerk" && !trade);
  return (
    <div className="sw-add">
      <select
        aria-label="Widgettyp"
        value={kind}
        onChange={(e) => pick(e.target.value as Kind)}
      >
        {Object.keys(icons).map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
      {needsDevice && (
        <select
          value={id}
          aria-label="Gerät"
          onChange={(e) => {
            choose(e.target.value);
            select("");
          }}
        >
          <option value="">Gerät wählen</option>
          {ds.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      )}
      {kind === "Messwert" && (
        <select
          value={metric}
          aria-label="Messwert"
          onChange={(e) => select(e.target.value)}
        >
          <option value="">
            {keys.length ? "Messwert wählen" : "Keine Messwerte"}
          </option>
          {keys.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      )}
      {kind === "Gewerk" && (
        <select
          value={trade}
          aria-label="Gewerk"
          onChange={(e) => group(e.target.value)}
        >
          <option value="">Gewerk wählen</option>
          {[...new Set(ds.map((d) => d.trade))].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      )}
      <button
        disabled={missing}
        onClick={() => insert({ kind, target, size: 1 })}
      >
        <Plus />
        Widget hinzufügen
      </button>
    </div>
  );
}
async function request(pid: number, body?: Data): Promise<Data> {
  const res = await fetch("/api/widgets/" + pid, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  const data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Dashboard konnte nicht gespeichert werden",
    );
  return data;
}
export default function Widgets(props: Props) {
  return <Dashboard key={props.p.id} {...props} />;
}
function Dashboard(props: Props) {
  const { p, ds, admin, monitor, onConfigured } = props;
  const [data, set] = useState<Data>(),
    [draft, edit] = useState<Settings>(),
    [busy, wait] = useState(false),
    [error, inform] = useState("");
  const [name, type] = useState("");
  const saved = data?.settings;
  const settings =
    draft ||
    (saved?.layouts.some((x) => x.name === props.selected)
      ? { ...saved, active: props.selected }
      : saved);
  useEffect(() => {
    if (!saved) return;
    if (props.editRequested) {
      props.handled();
      if (!draft && admin && !saved.locked) edit(settings);
    }
    if (draft) {
      if (props.lockRequested) {
        props.handled();
        inform("Änderungen vor dem Sperren speichern oder abbrechen.");
      }
      return;
    }
    if (props.lockRequested) {
      props.handled();
      if (admin && !saved.locked) void save({ ...saved, locked: true });
    }
    if (desktop && !saved.layouts.some((l) => l.name === props.selected))
      props.choose(saved.active);
  }, [saved, props.lockRequested, props.editRequested, draft]);

  const current = settings?.layouts.find((x) => x.name === settings.active);
  const list = current?.widgets ?? [];
  const custom = !!list.length;
  const changing = !!draft;
  useEffect(() => onConfigured?.(custom), [custom, onConfigured]);
  useEffect(() => {
    if (changing || busy || !props.visible) return;
    let valid = true,
      timer: number;
    async function read() {
      try {
        const x = await request(p.id);
        if (valid) {
          set(x);
          inform("");
        }
      } catch {
        if (valid) inform("Dashboard nicht erreichbar");
      }
      if (valid) timer = window.setTimeout(read, 10000);
    }
    read();
    return () => {
      valid = false;
      clearTimeout(timer);
    };
  }, [p.id, changing, busy, props.visible]);
  useEffect(() => {
    if (monitor || !admin) edit(undefined);
  }, [admin, monitor]);
  if (!settings || !data || !current)
    return error ? <small className="warning">{error}</small> : null;
  const cfg = settings,
    rev = data.revision;
  async function save(next: Settings) {
    if (busy) return;
    wait(true);
    try {
      const result = await request(p.id, { settings: next, revision: rev });
      set(result);
      props.choose(result.settings.active);
      edit(undefined);
      inform("");
    } catch (e) {
      inform(e instanceof Error ? e.message : "Speichern fehlgeschlagen");
    } finally {
      wait(false);
    }
  }
  function replace(widgets: Widget[]) {
    edit({
      ...cfg,
      layouts: cfg.layouts.map((x) =>
        x.name === cfg.active ? { ...x, widgets } : x,
      ),
    });
  }
  function move(i: number, by: number) {
    const next = [...list];
    next.splice(i + by, 0, ...next.splice(i, 1));
    replace(next);
  }
  function add(copy: boolean) {
    const label = name.trim();
    edit({
      ...cfg,
      active: label,
      layouts: [
        ...cfg.layouts,
        { name: label, widgets: copy ? [...list] : [] },
      ],
    });
    type("");
  }
  const available =
    !!name.trim() &&
    !cfg.layouts.some(
      (x) => x.name.toLowerCase() === name.trim().toLowerCase(),
    ) &&
    cfg.layouts.length < 16;
  function remove() {
    if (!confirm("Layout „" + cfg.active + "“ aus der Auswahl entfernen?"))
      return;
    const layouts = cfg.layouts.filter((x) => x.name !== cfg.active);
    edit({ ...cfg, active: layouts[0].name, layouts });
  }
  const editor = !!draft && admin && !monitor;
  return (
    <div className={"sw-widgets" + (editor ? " editing" : "")}>
      {!monitor && !admin && props.tools && (
        <div className="views">
          {cfg.layouts.map((l) => (
            <button key={l.name} onClick={() => props.choose(l.name)}>
              {l.name}
            </button>
          ))}
        </div>
      )}
      {!monitor && admin && (props.tools || editor) && (
        <fieldset className="sw-controls" disabled={busy}>
          <div className="sw-bar">
            {cfg.layouts.length > 1 && (
              <select
                aria-label="Dashboard-Layout"
                disabled={cfg.locked && !desktop}
                value={cfg.active}
                onChange={(e) => {
                  const next = { ...cfg, active: e.target.value };
                  editor
                    ? edit(next)
                    : desktop
                      ? props.choose(next.active)
                      : save(next);
                }}
              >
                {cfg.layouts.map((l) => (
                  <option key={l.name}>{l.name}</option>
                ))}
              </select>
            )}
            {desktop && !editor && (
              <button
                onClick={() =>
                  native("new", {
                    page: 0,
                    production: p.id,
                    layout: cfg.active,
                  })
                }
              >
                Layout in neuem Fenster öffnen
              </button>
            )}
            {editor ? (
              <>
                <strong>Layout bearbeiten · {cfg.active}</strong>
                <button className="primary" onClick={() => save(cfg)}>
                  <Check />
                  Speichern
                </button>
                <button
                  onClick={() => {
                    edit(undefined);
                    inform("");
                  }}
                >
                  <X />
                  Abbrechen
                </button>
                <button
                  disabled={!list.length}
                  onClick={() => {
                    if (confirm("Alle Widgets aus diesem Layout entfernen?"))
                      replace([]);
                  }}
                >
                  Zurücksetzen
                </button>
              </>
            ) : cfg.locked ? (
              <button
                onClick={() => {
                  if (confirm("Dashboard für Änderungen entsperren?"))
                    save({ ...cfg, locked: false });
                }}
              >
                <Lock />
                Layout gesperrt
              </button>
            ) : (
              <>
                <button onClick={() => edit(cfg)}>
                  <Settings2 />
                  Layout bearbeiten
                </button>
                {
                  <button onClick={() => save({ ...cfg, locked: true })}>
                    <LockOpen />
                    Layout sperren
                  </button>
                }
              </>
            )}
          </div>
          {editor && (
            <>
              <div className="sw-bar">
                <input
                  maxLength={50}
                  placeholder="Neuer Layoutname"
                  value={name}
                  onChange={(e) => type(e.target.value)}
                  aria-label="Neuer Layoutname"
                />
                <button disabled={!available} onClick={() => add(false)}>
                  <Plus />
                  Neues Layout
                </button>
                <button disabled={!available} onClick={() => add(true)}>
                  <Copy />
                  Als Kopie
                </button>
                {cfg.layouts.length > 1 && (
                  <button onClick={remove}>Layout entfernen</button>
                )}
              </div>
              {list.length < 48 ? (
                <Add ds={ds} insert={(w) => replace([...list, w])} />
              ) : (
                <small>48 Widgets erreicht</small>
              )}
            </>
          )}
        </fieldset>
      )}
      {error && (
        <small role="alert" className="warning">
          {error}
        </small>
      )}
      {custom && (
        <div className="sw-grid">
          {list.map((w, i) => {
            const Icon = icons[w.kind];
            const title =
              w.kind === "Gerät"
                ? ds.find((x) => String(x.id) === w.target)?.name || "Gerät"
                : w.kind === "Messwert"
                  ? w.target.split(":")[1]
                  : w.kind === "Gewerk"
                    ? w.target
                    : w.kind;
            const { value, detail, level } = display(w, props);
            return (
              <section className={"sw-size-" + w.size} key={i}>
                <div className="sw-title">
                  <Icon />
                  {title}
                </div>
                <div className={"sw-value " + (level || "")}>{value}</div>
                <small>{detail}</small>
                {editor && (
                  <div className="sw-edit">
                    <button
                      aria-label={title + " nach vorne"}
                      disabled={!i || busy}
                      onClick={() => move(i, -1)}
                    >
                      <ChevronLeft />
                    </button>
                    <button
                      aria-label={title + " nach hinten"}
                      disabled={i === list.length - 1 || busy}
                      onClick={() => move(i, 1)}
                    >
                      <ChevronRight />
                    </button>
                    <select
                      aria-label={title + " Breite"}
                      value={w.size}
                      disabled={busy}
                      onChange={(e) =>
                        replace(
                          list.map((x, j) =>
                            i === j ? { ...x, size: +e.target.value } : x,
                          ),
                        )
                      }
                    >
                      {[1, 2, 3, 4].map((n) => (
                        <option key={n} value={n}>
                          {n}/4
                        </option>
                      ))}
                    </select>
                    <button
                      aria-label={title + " entfernen"}
                      disabled={busy}
                      onClick={() => replace(list.filter((_, j) => i !== j))}
                    >
                      <Trash2 />
                    </button>
                  </div>
                )}
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
