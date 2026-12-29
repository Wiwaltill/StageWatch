import { Overlay } from "./Overlay";
import React, { useState, useEffect, useRef } from "react";
import type { Device, Production, State, EventRow } from "./main";
import "./operations.css";

type Rule = { key: string; metric?: string; value?: string; severity?: string };
export type Assessment = {
  state: string;
  detail: string;
  level: string;
  origin: string;
  rules: Rule[];
  required: boolean;
};
type Phase = {
  id: string;
  name: string;
  color: string;
  symbol: string;
  description: string;
  base: number;
  level: string;
  sound: boolean;
  escalate?: number;
  logInfo?: boolean;
  delay: number;
  recovery: number;
  grace: number;
  rules: Record<string, Rule[]>;
};
type Task = {
  id: string;
  title: string;
  trade: string;
  description: string;
  owner: string;
  priority: string;
  targets: string[];
};
type Plan = {
  phases: Phase[];
  general: Record<string, Rule[]>;
  tasks: Task[];
  start: string;
};
type Sample = {
  id: number;
  name: string;
  status: string;
  assessment: Assessment;
  trade: string;
  results: Device["results"];
  at: number;
};
type History = {
  id: number;
  version: number;
  started: number;
  finished: number | null;
  target: string;
  summary: string;
};
type Run = History & {
  data: {
    target: Phase;
    production: string;
    demo: number;
    manual: (Task & { comment: string; status: string; stamp: number })[];
    auto: Sample[];
    summary: string;
    issues?: { name: string; reason: string; level: string }[];
  };
};
export type Ops = {
  rev: number;
  plan: Plan;
  active: string;
  next: string;
  demand: number;
  since: number;
  scene: number;
  missing: number;
  manual: number;
  openManual: number;
  history: History[];
  changes: {
    id: number;
    previous: string;
    target: string;
    note: string;
    stamp: number;
  }[];
  matrix: Record<number, [Rule[], string][]>;
};
type Props = {
  inventory: Device[];
  p: Production;
  ds: Device[];
  s: State;
  page: number;
  expanded: boolean;
  go: (n: number) => void;
  alerts: EventRow[];
  live: boolean;
};
const levels: Record<string, string> = {
  info: "Information",
  warning: "Warnung",
  error: "Fehler",
  critical: "Kritisch",
};
const dates = (n: number) => new Date(n * 1000).toLocaleString("de-DE");
const elapsed = (n: number) =>
  [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
const newId = () =>
  Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const unexpected = (a: Assessment) =>
  !["Erfüllt", "Keine Anforderung", "Wartung"].includes(a.state);
const text = (rules: Rule[], labels: State["labels"]) =>
  rules
    .map((r) => [labels[r.key], r.metric, r.value].filter(Boolean).join(" "))
    .join(" + ") || "Keine Vorgabe";
async function api(path: string, body?: object) {
  try {
    const r = await fetch(
      "/api/" + path,
      body
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
        : {},
    );
    const data = await r.json();
    if (!r.ok)
      throw Error(
        typeof data.detail === "string" ? data.detail : "Eingaben prüfen",
      );
    return data;
  } catch (e) {
    alert(String(e));
    return false;
  }
}
function Severity({
  value,
  set,
  inherit = false,
}: {
  value: string;
  set: (v: string) => void;
  inherit?: boolean;
}) {
  return (
    <select value={value} onChange={(e) => set(e.target.value)}>
      {inherit && <option value="">Phasenstufe</option>}
      {Object.entries(levels).map(([v, n]) => (
        <option key={v} value={v}>
          {n}
        </option>
      ))}
    </select>
  );
}
function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  return (
    <Overlay close={close}>
      <section className="sheet">
        <div className="row">
          <h2 className="grow">{title}</h2>
          <button onClick={close}>Schließen</button>
        </div>
        {children}
      </section>
    </Overlay>
  );
}
export function AssessmentTag({ a }: { a: Assessment }) {
  const bad = unexpected(a) && a.state !== "Nicht konfiguriert";
  return (
    <small className={bad ? a.level : ""} title={a.origin + " · " + a.detail}>
      {a.state === "Erfüllt" ? "✓ " : bad ? "! " : "– "}
      {a.state}
      {bad ? " · " + levels[a.level] : ""}
    </small>
  );
}
export function Operations(props: Props) {
  const { p, ds, s, page, go, alerts, live } = props;
  const o = p.ops,
    phases = o.plan.phases,
    i = phases.findIndex((x) => x.id === o.active),
    current = phases[i],
    next = phases[(i + 1) % phases.length],
    previous = phases[(i + phases.length - 1) % phases.length];
  const [preview, set] = useState<{
    target: Phase;
    rev: number;
    items: Sample[];
  }>();
  const send = (action: string, data: object = {}) =>
    api("ops/" + p.id, { action, rev: o.rev, ...data });
  async function review(target: Phase) {
    if (target === current) return;
    const items = await send("preview", { target: target.id });
    if (items) set({ target, items, rev: o.rev });
  }
  const last = o.history.find((x) => x.finished);
  const failed = ds.filter((x) => x.assessment.state === "Nicht erfüllt");
  const blockers = ds.filter(
    (x) =>
      unexpected(x.assessment) &&
      x.assessment.required &&
      x.assessment.level === "critical",
  );
  return (
    <div
      className="ops"
      hidden={!props.expanded && ![3, 4, 5, 6].includes(page)}
    >
      {" "}
      {props.expanded && (
        <>
          <div className="phasebar">
            <button
              disabled={phases.length === 1}
              title={"Zurück · " + previous.name}
              onClick={() => review(previous)}
            >
              ‹
            </button>
            <select
              aria-label="Aktive Phase"
              style={{ color: current.color }}
              value={current.id}
              onChange={(e) =>
                review(phases.find((x) => x.id === e.target.value)!)
              }
            >
              {phases.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.symbol} {x.name}
                </option>
              ))}
            </select>
            <button
              disabled={phases.length === 1}
              title={"Weiter · " + next.name}
              onClick={() => review(next)}
            >
              ›
            </button>
            <div>
              {elapsed(s.now - o.since)}
              <small>Seit {dates(o.since)}</small>
            </div>
            <div className="grow" />
            <button onClick={() => send("demand")}>
              Timecode-Bedarf {o.demand ? "an" : "aus"}
            </button>
            {!!p.demo && (
              <select
                aria-label="Demo-Szenario"
                value={o.scene}
                onChange={(e) => send("scene", { scene: +e.target.value })}
              >
                {s.scenes.map((x, j) => (
                  <option key={x} value={j}>
                    Demo · {x}
                  </option>
                ))}
              </select>
            )}
            {o.active !== o.plan.start && (
              <button
                onClick={() =>
                  review(phases.find((x) => x.id === o.plan.start)!)
                }
              >
                Zur Startphase
              </button>
            )}
            <button onClick={() => go(5)}>Erwartungen</button>
            <button onClick={() => go(6)}>Phasen</button>
          </div>
          {page === 0 && (
            <div className="phaseStats">
              <button onClick={() => go(4)}>
                {next.name} · {o.missing} ungeklärt · {o.manual} manuell
              </button>
              <span>
                ✕ {failed.length} unerfüllt · {o.openManual} manuell offen
              </span>
              <strong className={blockers.length ? "critical" : ""}>
                ⚠ {blockers.length} kritisch
              </strong>
              <button onClick={() => go(4)}>
                Letzter Check ·{" "}
                {last ? last.target + " · " + last.summary : "–"}
              </button>
            </div>
          )}
        </>
      )}{" "}
      {preview && (
        <Modal
          title={current.name + " → " + preview.target.name}
          close={() => set(undefined)}
        >
          <p>
            {preview.target.description} · {preview.target.grace} s Übergang ·{" "}
            {levels[preview.target.level]}
          </p>
          <strong>
            {
              preview.items.filter(
                (x) =>
                  x.assessment.required &&
                  !ds.find((d) => d.id === x.id)?.assessment.required,
              ).length
            }{" "}
            neu erforderlich ·{" "}
            {
              preview.items.filter((x) =>
                ["error", "warning", "stale"].includes(x.status),
              ).length
            }{" "}
            bestehende Probleme ·{" "}
            {
              preview.items.filter(
                (x) =>
                  x.assessment.required &&
                  unexpected(x.assessment) &&
                  x.assessment.level === "critical",
              ).length
            }{" "}
            kritische Abweichungen
          </strong>
          <details>
            <summary>Geänderte Regeln und Probleme ansehen</summary>
            {preview.items.map((x) => {
              const before = ds.find((y) => y.id === x.id)?.assessment,
                a = x.assessment;
              const changed =
                JSON.stringify(before?.rules) !== JSON.stringify(a.rules) ||
                before?.level !== a.level;
              if (
                !changed &&
                !unexpected(a) &&
                !["warning", "error", "stale"].includes(x.status)
              )
                return null;
              return (
                <div key={x.id}>
                  <strong>{x.name}</strong>{" "}
                  {a.required && !before?.required
                    ? " · Neu erforderlich"
                    : changed
                      ? " · Geändert"
                      : ""}{" "}
                  {["warning", "error", "stale"].includes(x.status)
                    ? " · Technisches Problem"
                    : ""}
                  <small>{text(a.rules, s.labels)}</small>
                  <AssessmentTag a={a} />
                </div>
              );
            })}
          </details>
          <button
            className="primary"
            disabled={!live || preview.rev !== o.rev}
            onClick={async () => {
              if (
                await send("switch", {
                  target: preview.target.id,
                  confirm: true,
                  rev: preview.rev,
                })
              )
                set(undefined);
            }}
          >
            Wechsel ausdrücklich bestätigen
          </button>
        </Modal>
      )}
      {page === 6 && <Setup key={o.rev} {...props} />}
      {page === 5 && <Matrix key={o.rev} {...props} ds={props.inventory} />}
      {page === 4 && <Checks {...props} />}
      {page === 3 && (
        <details>
          <summary>Phasenwechsel · {o.changes.length}</summary>
          {o.changes.map((x) => (
            <p key={x.id}>
              {dates(x.stamp)} · {x.previous} → {x.target} {x.note}
            </p>
          ))}
        </details>
      )}
    </div>
  );
}

function Setup({ p }: Props) {
  const o = p.ops,
    [plan, set] = useState(o.plan),
    [id, choose] = useState(o.active),
    [tab, show] = useState(false);
  const ps = plan.phases,
    i = ps.findIndex((x) => x.id === id),
    x = ps[i];
  const change = (v: Partial<Phase>) =>
    set({ ...plan, phases: ps.map((y) => (x === y ? { ...y, ...v } : y)) });
  function move(delta: number) {
    const a = [...ps];
    a.splice(i, 1);
    a.splice(i + delta, 0, x);
    set({ ...plan, phases: a });
  }
  function add(copy: boolean) {
    const y = {
      ...x,
      id: newId(),
      name: copy ? x.name + " Kopie" : "Neue Phase",
      rules: copy ? x.rules : {},
    };
    set({
      ...plan,
      phases: [...ps, y],
      tasks: plan.tasks.map((t) =>
        copy && t.targets.includes(id)
          ? { ...t, targets: [...t.targets, y.id] }
          : t,
      ),
    });
    choose(y.id);
  }
  return (
    <section className="panel">
      <div className="views">
        <button onClick={() => show(false)}>Phasen</button>
        <button onClick={() => show(true)}>
          Manuelle Prüfpunkte ({plan.tasks.length})
        </button>
        <div className="grow" />
        <button
          className="primary"
          onClick={() =>
            api("ops/" + p.id, { action: "plan", rev: o.rev, plan })
          }
        >
          Änderungen speichern
        </button>
      </div>
      {!tab ? (
        <>
          <div className="views">
            {ps.map((y) => (
              <button
                key={y.id}
                className={y === x ? "primary" : ""}
                onClick={() => choose(y.id)}
              >
                {y.symbol} {y.name}
                {plan.start === y.id ? " ★" : ""}
              </button>
            ))}
          </div>
          <div className="pair phaseFields">
            <label>
              Name
              <input
                value={x.name}
                onChange={(e) => change({ name: e.target.value })}
              />
            </label>
            <label>
              Symbol
              <input
                value={x.symbol}
                onChange={(e) => change({ symbol: e.target.value })}
              />
            </label>
            <label>
              Farbe
              <input
                type="color"
                value={x.color}
                onChange={(e) => change({ color: e.target.value })}
              />
            </label>
            <label>
              Beschreibung
              <input
                value={x.description}
                onChange={(e) => change({ description: e.target.value })}
              />
            </label>
            <label>
              Standardverhalten
              <select
                value={x.base}
                onChange={(e) => change({ base: +e.target.value })}
              >
                {[
                  "Aufbau",
                  "Systemcheck",
                  "Einlass",
                  "Show",
                  "Pause",
                  "Showende",
                  "Abbau",
                ].map((n, j) => (
                  <option key={n} value={j}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Alarmstufe
              <Severity value={x.level} set={(level) => change({ level })} />
            </label>
            {(["grace", "delay", "recovery"] as const).map((k, j) => (
              <label key={k}>
                {["Übergang", "Auslösung", "Erholung"][j]} (s)
                <input
                  type="number"
                  min={0}
                  max={3600}
                  value={x[k]}
                  onChange={(e) => change({ [k]: +e.target.value })}
                />
              </label>
            ))}
            <label>
              Fehler eskalieren nach (s, 0 = aus)
              <input
                type="number"
                min={0}
                value={x.escalate || 0}
                onChange={(e) => change({ escalate: +e.target.value })}
              />
            </label>
            <label>
              Hinweise protokollieren
              <input
                type="checkbox"
                checked={x.logInfo !== false}
                onChange={(e) => change({ logInfo: e.target.checked })}
              />
            </label>
            <label>
              Ton zulassen
              <input
                type="checkbox"
                checked={x.sound}
                onChange={(e) => change({ sound: e.target.checked })}
              />
            </label>
          </div>
          <div className="views">
            <button onClick={() => add(false)}>+ Phase</button>
            <button onClick={() => add(true)}>Duplizieren</button>
            <button disabled={!i} onClick={() => move(-1)}>
              ←
            </button>
            <button disabled={i === ps.length - 1} onClick={() => move(1)}>
              →
            </button>
            <button onClick={() => set({ ...plan, start: id })}>
              ★ Startphase
            </button>
            <button
              disabled={o.active === id || plan.start === id}
              onClick={() => {
                if (confirm("Phase und ihre Zuordnungen entfernen?")) {
                  choose(o.active);
                  set({
                    ...plan,
                    phases: ps.filter((y) => y !== x),
                    tasks: plan.tasks.map((t) => ({
                      ...t,
                      targets: t.targets.filter((v) => v !== id),
                    })),
                  });
                }
              }}
            >
              Löschen
            </button>
          </div>
          <small>
            ★ Startphase für den nächsten Durchlauf. Ein Neustart behält die
            aktive Phase bei. Individuelle Regeln unter Erwartungen bearbeiten.
          </small>
        </>
      ) : (
        <>
          <button
            onClick={() =>
              set({
                ...plan,
                tasks: [
                  {
                    id: newId(),
                    title: "Neuer Punkt",
                    description: "",
                    owner: "",
                    trade: "Allgemein",
                    priority: "error",
                    targets: [id],
                  },
                  ...plan.tasks,
                ],
              })
            }
          >
            + Prüfpunkt
          </button>
          {plan.tasks.map((t) => {
            const patch = (v: Partial<Task>) =>
              set({
                ...plan,
                tasks: plan.tasks.map((y) => (y === t ? { ...t, ...v } : y)),
              });
            return (
              <details key={t.id}>
                <summary>
                  {t.trade} · {t.title} {!t.targets.length && "⚠ Ziel wählen"}
                </summary>
                <div className="pair">
                  {(["title", "trade", "description", "owner"] as const).map(
                    (k, j) => (
                      <label key={k}>
                        {
                          ["Titel", "Gewerk", "Beschreibung", "Verantwortlich"][
                            j
                          ]
                        }
                        <input
                          value={t[k]}
                          onChange={(e) => patch({ [k]: e.target.value })}
                        />
                      </label>
                    ),
                  )}
                  <Severity
                    value={t.priority}
                    set={(priority) => patch({ priority })}
                  />
                </div>
                <div className="views">
                  {ps.map((y) => (
                    <label key={y.id}>
                      <input
                        type="checkbox"
                        checked={t.targets.includes(y.id)}
                        onChange={(e) =>
                          patch({
                            targets: e.target.checked
                              ? [...t.targets, y.id]
                              : t.targets.filter((a) => a !== y.id),
                          })
                        }
                      />
                      {y.name}
                    </label>
                  ))}
                  <button
                    onClick={() =>
                      set({ ...plan, tasks: plan.tasks.filter((a) => a !== t) })
                    }
                  >
                    Entfernen
                  </button>
                </div>
              </details>
            );
          })}
        </>
      )}
    </section>
  );
}

function Matrix({ p, ds, s }: Props) {
  const o = p.ops,
    ps = o.plan.phases,
    [q, search] = useState(""),
    [group, by] = useState<"trade" | "location">("trade"),
    [filter, show] = useState(""),
    [selection, select] = useState<number[]>([]),
    [cell, open] = useState<{ id: number; j: number }>(),
    [rules, edit] = useState<Rule[]>([]),
    [scope, setScope] = useState("d"),
    [pre, mode] = useState(false),
    [clip, copy] = useState<Rule[]>([]),
    [from, setFrom] = useState(0),
    [to, setTo] = useState(1);
  const visible = ds
    .filter(
      (x) =>
        (!filter || x[group] === filter) &&
        x.name.toLowerCase().includes(q.toLowerCase()),
    )
    .sort((a, b) => a[group].localeCompare(b[group]));
  const j = cell?.j || 0,
    d = ds.find((x) => x.id === cell?.id),
    selected = selection.filter((id) => ds.some((x) => x.id === id)),
    phase = ps[j];
  const ids = d && selected.includes(d.id) ? selected : d ? [d.id] : [];
  const targets = ds.filter((x) =>
    scope === "d"
      ? ids.includes(x.id)
      : scope === "g"
        ? x.trade === d?.trade
        : true,
  );
  const keys =
    d?.capabilities.filter(
      (k) => scope !== "d" || targets.every((t) => t.capabilities.includes(k)),
    ) || [];
  const metrics =
    d?.metrics.filter(
      (k) => scope !== "d" || targets.every((t) => t.metrics.includes(k)),
    ) || [];
  const save = (plan: Plan) =>
    api("ops/" + p.id, { action: "plan", rev: o.rev, plan });
  async function apply(reset: boolean) {
    const plan = structuredClone(o.plan),
      map = scope === "all" ? plan.general : plan.phases[j].rules;
    const paths =
      scope === "d"
        ? ids.map((id) => "d:" + id)
        : [scope === "g" ? "g:" + d?.trade : "*"];
    for (const key of paths) {
      const path = (pre && scope !== "all" ? "pre:" : "") + key;
      if (reset) delete map[path];
      else map[path] = rules;
    }
    if (await save(plan)) open(undefined);
  }
  function pick(x: Device, index: number, prep = false, level = "d") {
    const map = ps[index].rules,
      key = level === "g" ? "g:" + x.trade : level === "d" ? "d:" + x.id : "*";
    open({ id: x.id, j: index });
    setScope(level);
    mode(prep);
    edit(
      level === "all"
        ? o.plan.general["*"] || []
        : map[(prep ? "pre:" : "") + key] ||
            (level === "d"
              ? prep
                ? x.previews[index][0]
                : o.matrix[x.id][index][0]
              : []),
    );
  }
  return (
    <>
      <div className="views">
        <input
          className="matrixSearch"
          placeholder="Objekt suchen"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          value={group}
          onChange={(e) => {
            by(e.target.value as typeof group);
            show("");
          }}
        >
          <option value="trade">Gewerk</option>
          <option value="location">Standort</option>
        </select>
        <select value={filter} onChange={(e) => show(e.target.value)}>
          <option value="">Alle Gruppen</option>
          {Array.from(new Set(ds.map((x) => x[group]))).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <button onClick={() => select(visible.map((x) => x.id))}>
          Alle sichtbaren auswählen
        </button>
        <button onClick={() => select([])}>
          Auswahl löschen ({selected.length})
        </button>
      </div>
      <details>
        <summary>Phasenkonfiguration kopieren</summary>
        <div className="views">
          {[from, to].map((v, i) => (
            <select
              key={i}
              value={v}
              onChange={(e) => (i ? setTo : setFrom)(+e.target.value)}
            >
              {ps.map((x, k) => (
                <option key={k} value={k}>
                  {x.name}
                </option>
              ))}
            </select>
          ))}
          <button
            disabled={from === to || !ps[to]}
            onClick={() => {
              if (!confirm("Zielregeln und Alarmverhalten ersetzen?")) return;
              const plan = structuredClone(o.plan),
                { id, name } = ps[to];
              plan.phases[to] = { ...ps[from], id, name };
              save(plan);
            }}
          >
            Quelle → Ziel
          </button>
        </div>
      </details>
      <small>
        Automatisch · Vorgaben folgen den Geräteprüfungen und der Betriebsphase.
        Eigene Regeln haben Vorrang. Zum Ändern eine Zelle wählen.
      </small>
      <div className="matrix">
        <table
          style={{
            minWidth:
              "calc(clamp(210px, 17vw, 340px) + " + ps.length * 164 + "px)",
          }}
        >
          <thead>
            <tr>
              <th>Objekt</th>
              {ps.map((x) => (
                <th key={x.id}>
                  {x.symbol} {x.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((x, index) => (
              <React.Fragment key={x.id}>
                {visible[index - 1]?.[group] !== x[group] && (
                  <tr className="groupRow">
                    <td colSpan={ps.length + 1}>{x[group]}</td>
                  </tr>
                )}
                <tr>
                  <td>
                    <label>
                      <input
                        type="checkbox"
                        checked={selected.includes(x.id)}
                        onChange={(e) =>
                          select(
                            e.target.checked
                              ? [...selected, x.id]
                              : selected.filter((id) => id !== x.id),
                          )
                        }
                      />
                      {x.name}
                    </label>
                  </td>
                  {ps.map((y, index) => {
                    const [rs, origin] = o.matrix[x.id][index];
                    return (
                      <td key={y.id}>
                        <button onClick={() => pick(x, index)}>
                          {!rs.length &&
                          origin === "Automatisch" &&
                          !x.checks.length
                            ? "Keine Prüfung"
                            : text(rs, s.labels)}
                          <small>
                            {origin === "Objekt" ? "★ " : ""}
                            {origin}
                            {x.previews[index][1].includes("Vorab")
                              ? " · Vorab"
                              : ""}
                          </small>
                        </button>
                      </td>
                    );
                  })}
                </tr>
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
      {cell && d && (
        <Modal
          title={phase.name + " · " + d.name}
          close={() => open(undefined)}
        >
          <select
            value={scope}
            onChange={(e) => pick(d, j, pre, e.target.value)}
          >
            <option value="d">Objekte ({ids.length})</option>
            <option value="g">Gewerk · {d.trade}</option>
            <option value="*">Phase</option>
            <option value="all">Allgemein</option>
          </select>
          {scope !== "all" && (
            <label>
              <input
                type="checkbox"
                checked={pre}
                onChange={(e) => pick(d, j, e.target.checked, scope)}
              />{" "}
              Separate Vorabprüfung
            </label>
          )}
          <small>
            Regeln gelten für passende Fähigkeiten · {targets.length} Objekte.
            Eine eigene Liste ersetzt die geerbte Liste.
          </small>
          {rules.map((r, i) => {
            const patch = (v: Partial<Rule>) =>
              edit(rules.map((a, n) => (n === i ? { ...a, ...v } : a)));
            return (
              <div key={i} className="views">
                <select
                  value={r.key}
                  onChange={(e) =>
                    patch({ key: e.target.value, metric: "", value: "" })
                  }
                >
                  {keys.map((k) => (
                    <option key={k} value={k}>
                      {s.labels[k]}
                    </option>
                  ))}
                </select>
                {["min", "max"].includes(r.key) && (
                  <select
                    value={r.metric || ""}
                    onChange={(e) => patch({ metric: e.target.value })}
                  >
                    <option value="">Messwert</option>
                    {metrics.map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                )}
                {["min", "max", "age", "hdmi", "source"].includes(r.key) && (
                  <input
                    placeholder="Sollwert"
                    value={r.value || ""}
                    onChange={(e) => patch({ value: e.target.value })}
                  />
                )}
                <Severity
                  inherit
                  value={r.severity || ""}
                  set={(v) => patch({ severity: v || undefined })}
                />
                <button onClick={() => copy([r])}>Kopieren</button>
                <button onClick={() => edit(rules.filter((_, n) => n !== i))}>
                  ×
                </button>
              </div>
            );
          })}
          <div className="views">
            <button onClick={() => edit([...rules, { key: keys[0] }])}>
              + Regel
            </button>
            <button onClick={() => copy(rules)}>Liste kopieren</button>
            <button
              disabled={!clip.length}
              onClick={() => edit([...rules, ...clip])}
            >
              Einfügen
            </button>
            <button onClick={() => edit([])}>Keine Vorgabe</button>
          </div>
          <button onClick={() => apply(true)}>Zurücksetzen · erben</button>
          <button
            className="primary"
            disabled={rules.some((r) => !keys.includes(r.key))}
            onClick={() => apply(false)}
          >
            Speichern
          </button>
        </Modal>
      )}
    </>
  );
}
function Checks({ p, s, live }: Props) {
  const o = p.ops,
    [id, target] = useState(o.next),
    [run, set] = useState<Run>(),
    [filter, show] = useState("");
  async function load(n: number) {
    const r = await api("runs/" + n);
    if (r) set(r);
  }
  async function start(key: string) {
    const n = await api("ops/" + p.id, {
      action: "start",
      target: key,
      rev: o.rev,
    });
    if (n) await load(n);
  }
  async function update(action: string, v: object = {}) {
    if (!run) return;
    const r = await api("runs/" + run.id, {
      action,
      version: run.version,
      ...v,
    });
    if (r) set(r);
  }
  const auto = run?.data.auto || [],
    manual = run?.data.manual || [];
  const pending = manual.filter((x) => x.status === "Offen").length;
  const bad = auto.filter((x) => unexpected(x.assessment));
  const count = (state: string) =>
    auto.filter((x) => x.assessment.state === state).length;
  const done = manual.length - pending + auto.length,
    total = manual.length + auto.length;
  return (
    <section className="panel">
      <div className="views">
        <label>
          Zielphase{" "}
          <select value={id} onChange={(e) => target(e.target.value)}>
            {o.plan.phases.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <button
          id="start-check"
          disabled={!live}
          className="primary"
          onClick={() => start(id)}
        >
          Vorabprüfung starten
        </button>
        <select
          aria-label="Prüfläufe"
          value={run?.id || ""}
          onChange={(e) => load(+e.target.value)}
        >
          <option value="" disabled>
            Historie und laufende Checks
          </option>
          {o.history.map((x) => (
            <option key={x.id} value={x.id}>
              #{x.id} · {dates(x.started)} · {x.target} ·{" "}
              {x.finished ? x.summary : "In Arbeit"}
            </option>
          ))}
        </select>
        {run && <button onClick={() => load(run.id)}>Neu laden</button>}
      </div>
      {run &&
        o.history.some((x) => x.id === run.id && x.version > run.version) && (
          <p role="alert">Dieser Lauf wurde geändert. Bitte neu laden.</p>
        )}
      {!run ? (
        <p>
          Die aktive Phase bleibt erhalten. Der Check verwendet die letzten
          Messwerte und eine neue leere Checkliste.
        </p>
      ) : (
        <>
          <h2>
            #{run.id} · {run.data.target.name} · {dates(run.started)} ·{" "}
            {elapsed((run.finished || s.now) - run.started)}
          </h2>
          <progress value={done} max={total || 1} />
          <strong>
            {done} / {total} bearbeitet · {pending} manuell offen
          </strong>
          <div className="views">
            {[
              "Erfüllt",
              "Nicht erfüllt",
              "Nicht überprüfbar",
              "Nicht konfiguriert",
              "Veraltet",
              "Folgefehler",
              "Wartung",
            ].map((k) => (
              <button
                key={k}
                className={filter === k ? "primary" : ""}
                onClick={() => show(filter === k ? "" : k)}
              >
                {k} · {count(k)}
              </button>
            ))}
          </div>
          <div>
            ⚠ {bad.filter((x) => x.assessment.level === "warning").length}{" "}
            Warnungen ·{" "}
            {
              bad.filter(
                (x) =>
                  x.assessment.level === "critical" && x.assessment.required,
              ).length
            }{" "}
            kritische Blocker ·{" "}
            {manual.filter((t) => t.status === "Fehlgeschlagen").length} manuell
            fehlgeschlagen
          </div>
          <div className="views">
            {run.finished ? (
              <>
                <button onClick={() => start(run.data.target.id)}>
                  Wiederholen
                </button>
                <a href={"/api/runs/" + run.id + "/pdf"}>PDF herunterladen</a>
                <button onClick={() => window.print()}>Drucken</button>
              </>
            ) : (
              <>
                <button onClick={() => update("retry")}>
                  Abweichungen neu prüfen
                </button>
                <button
                  className="primary"
                  disabled={pending > 0}
                  onClick={() => update("finish")}
                >
                  Abschließen
                </button>
              </>
            )}
          </div>
          {!!run.data.issues?.length && (
            <details>
              <summary>
                Bestehende Meldungen beim Start ({run.data.issues.length})
              </summary>
              {run.data.issues.map((x, i) => (
                <p key={i}>
                  {x.name} · {levels[x.level]} · {x.reason}
                </p>
              ))}
            </details>
          )}
          {manual.map((t) => (
            <details key={run.id + "-" + t.id + "-" + t.stamp} className="task">
              <summary>
                {t.trade} · {t.title} · {levels[t.priority]} · {t.status}
              </summary>
              <small>
                {t.description} {t.owner} {t.stamp ? dates(t.stamp) : ""}
              </small>
              {run.finished ? (
                <p>{t.comment}</p>
              ) : (
                <form
                  className="inline"
                  onSubmit={(e) => {
                    e.preventDefault();
                    update("manual", {
                      task: t.id,
                      ...Object.fromEntries(new FormData(e.currentTarget)),
                    });
                  }}
                >
                  <select name="status" defaultValue={t.status}>
                    {[
                      "Offen",
                      "Bestanden",
                      "Fehlgeschlagen",
                      "Nicht zutreffend",
                      "Übersprungen",
                    ].map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                  <input
                    name="comment"
                    defaultValue={t.comment}
                    placeholder="Kommentar / Begründung"
                  />
                  <button>Bestätigen</button>
                </form>
              )}
            </details>
          ))}
          {auto
            .filter((x) => !filter || x.assessment.state === filter)
            .map((x) => (
              <details key={x.id}>
                <summary>
                  {x.name} · {x.assessment.state} · {x.assessment.detail}
                </summary>
                <p>
                  {dates(x.at)} · {x.assessment.origin} ·{" "}
                  {text(x.assessment.rules, s.labels)} ·{" "}
                  {levels[x.assessment.level]}
                </p>
                <pre>{JSON.stringify(x.results, null, 2)}</pre>
              </details>
            ))}
        </>
      )}
    </section>
  );
}
