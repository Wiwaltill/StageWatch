import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  LayoutDashboard,
  Server,
  Layers,
  ScrollText,
  Maximize,
  Minimize,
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
  Video,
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

const labels = {
  ok: "Funktionsfähig",
  warning: "Warnung",
  error: "Fehler",
  unknown: "Unbekannt",
  maintenance: "Wartung",
};
type Level = keyof typeof labels;
const levels = Object.keys(labels) as Level[];
const icons = {
  ok: CheckCircle2,
  warning: TriangleAlert,
  error: CircleX,
  unknown: CircleHelp,
  maintenance: Wrench,
};
const trades: Record<string, typeof Server> = {
  Audio: AudioLines,
  Licht: Lightbulb,
  Video,
  Netzwerk: Network,
};
const pages = ["Dashboard", "Geräte", "Produktionen", "Störungsprotokoll"];
type Production = { id: number; name: string; demo: number };
type Device = {
  id: number;
  name: string;
  production: number;
  trade: string;
  location: string;
  host: string;
  port: number;
  adapter: string;
  dependency: number | null;
  maintenance: boolean;
  alerts: string;
  status: Level;
  network: Level;
  communication: Level;
  operation: Level;
  checked: number | null;
};
type EventRow = {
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
type State = {
  productions: Production[];
  devices: Device[];
  incidents: EventRow[];
  now: number;
  adapters: string[];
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
function App() {
  const [s, set] = useState<State>(),
    [live, connect] = useState(false),
    [pid, select] = useState(Number(localStorage.production)),
    [page, go] = useState(0),
    [filter, show] = useState(""),
    [query, search] = useState(""),
    [trade, group] = useState(""),
    [location, locate] = useState(""),
    [editor, edit] = useState<Editor>(),
    [full, expand] = useState(false);
  useEffect(() => {
    let socket: WebSocket,
      last = 0,
      retry: number;
    function open() {
      last = Date.now();
      socket = new WebSocket("ws://" + window.location.host + "/ws");
      socket.onmessage = (e) => {
        last = Date.now();
        set(JSON.parse(e.data));
        connect(true);
      };
      socket.onclose = () => {
        connect(false);
        retry = window.setTimeout(open, 1500);
      };
    }
    open();
    const timer = setInterval(() => {
      if (last && Date.now() - last > 4500) {
        connect(false);
        socket.close();
      }
    }, 1000);
    document.onfullscreenchange = () => expand(!!document.fullscreenElement);
    return () => {
      clearInterval(timer);
      clearTimeout(retry);
      socket.onclose = null;
      socket.close();
    };
  }, []);
  if (!s) return <main>Verbindung zu StageWatch wird hergestellt …</main>;
  const p = s.productions.find((x) => x.id === pid) ?? s.productions[0];
  const ds = s.devices.filter((d) => d.production === p.id);
  const events = s.incidents.filter((e) => e.production === p.id);
  const active = events.filter((e) => !e.end);
  const alerts = active.filter((e) => {
    const a = ds.find((d) => d.id === e.device)?.alerts;
    return !e.ack && (a === "all" || a === e.level);
  });
  const unique = (k: "trade" | "location") =>
    Array.from(new Set(ds.map((d) => d[k])));
  const visible = ds.filter(
    (d) =>
      (!filter || d.status === filter) &&
      (!trade || trade === d.trade) &&
      (!location || location === d.location) &&
      [d.name, d.host, d.trade, d.location]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  function reset() {
    show("");
    search("");
    group("");
    locate("");
  }
  function change(id: number) {
    localStorage.production = id;
    select(id);
    reset();
    edit(undefined);
  }
  function navigate(n: number) {
    go(n);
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
    const data = Object.fromEntries(new FormData(e.currentTarget));
    const id = editor.item?.id;
    const result = await request(
      editor.kind + (id ? "?id=" + id : ""),
      editor.kind === "devices"
        ? {
            ...data,
            production: p.id,
            maintenance: !!data.maintenance,
            port: Number(data.port || 443),
            dependency: Number(data.dependency) || null,
          }
        : data,
    );
    if (result !== false) {
      edit(undefined);
      reset();
      if (editor.kind === "productions") change(result);
    }
  }
  function incident(e: EventRow, compact = false) {
    const Icon = icons[e.level];
    return (
      <div key={e.id} className="event">
        <Icon size={18} className={e.level} />
        <div className="grow">
          <strong>{e.name}</strong>
          <small>
            {e.reason} · {labels[e.level]}
          </small>
          <small>
            {!compact &&
              new Date(e.start * 1000).toLocaleDateString("de-DE") + " "}
            {time(e.start)} {e.end ? " – " + time(e.end) : ""} ·{" "}
            {duration((e.end ?? s!.now) - e.start)}
          </small>
        </div>
        {e.ack ? (
          <small>Quittiert {time(e.ack)}</small>
        ) : !e.end ? (
          <button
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
  const d = editor?.kind === "devices" ? editor.item : undefined;
  return (
    <>
      <header>
        <div className="brand">
          <Activity size={29} strokeWidth={2.6} />
          StageWatch
        </div>
        <nav>
          {pages.map((title, i) => {
            const Icon = [LayoutDashboard, Server, Layers, ScrollText][i];
            return (
              <button
                key={i}
                className={page === i ? "current" : ""}
                onClick={() => navigate(i)}
              >
                <Icon />
                {title}
                {i === 3 && !!alerts.length && <b>{alerts.length}</b>}
              </button>
            );
          })}
        </nav>
        <div className="tools">
          <span className={live ? "ok" : "error"}>
            <i />
            {live ? "Verbunden" : "Getrennt"}
          </span>
          <button
            aria-label="Vollbild"
            title="Vollbild"
            onClick={() =>
              document.fullscreenElement
                ? document.exitFullscreen()
                : document.documentElement
                    .requestFullscreen()
                    .catch(() =>
                      alert("Vollbild ist in diesem Browser nicht verfügbar."),
                    )
            }
          >
            {full ? <Minimize /> : <Maximize />}
          </button>
        </div>
      </header>
      <main>
        {!live && (
          <div role="alert">
            Serververbindung verloren · Letzter Stand {time(s.now)} · Verbinde
            erneut …
          </div>
        )}
        <div className="heading">
          <div>
            <h1>{pages[page]}</h1>
            <div className="row">
              <label className="picker">
                <Layers />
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
              {!!p.demo && <em>DEMO</em>}
            </div>
          </div>
          {page === 0 ? (
            <div className="clock">
              {time(s.now)}
              <small>
                {new Date(s.now * 1000).toLocaleDateString("de-DE", {
                  weekday: "long",
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                })}
              </small>
            </div>
          ) : (
            page !== 3 && (
              <button
                className="primary"
                onClick={() =>
                  edit(
                    page === 1 ? { kind: "devices" } : { kind: "productions" },
                  )
                }
              >
                <Plus />
                {page === 1 ? "Gerät hinzufügen" : "Neue Produktion"}
              </button>
            )
          )}
        </div>
        {page === 0 && (
          <div className="cards">
            {levels.map((l) => {
              const Icon = icons[l],
                n = ds.filter((x) => x.status === l).length;
              return (
                <button
                  key={l}
                  className={l + (filter === l ? " selected" : "")}
                  onClick={() => show(filter === l ? "" : l)}
                >
                  <span>
                    <Icon />
                    {labels[l]}
                  </span>
                  <strong>{n}</strong>
                  <div className="bar">
                    <div
                      style={{ width: (100 * n) / (ds.length || 1) + "%" }}
                    />
                  </div>
                </button>
              );
            })}
          </div>
        )}
        {page < 2 && (
          <div className={page === 0 ? "grid" : ""}>
            <section>
              <div className="sectionTitle">
                <h2>
                  Geräteübersicht{" "}
                  <small>
                    {visible.length} / {ds.length}
                  </small>
                </h2>
                <label className="search">
                  <Search />
                  <input
                    placeholder="Gerät suchen …"
                    value={query}
                    onChange={(e) => search(e.target.value)}
                  />
                </label>
              </div>
              <div className="filters">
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
                        "Status",
                        "",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((x) => {
                      const Icon = trades[x.trade] || Monitor;
                      const dep = ds.find((y) => y.id === x.dependency);
                      return (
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
                                <small>{x.host}</small>
                                {dep && (
                                  <small className={dep.status}>
                                    ↳ {dep.name} · {labels[dep.status]}
                                  </small>
                                )}
                              </div>
                            </div>
                          </td>
                          <td>{x.trade}</td>
                          <td>{x.location}</td>
                          {(
                            ["network", "communication", "operation"] as const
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
            {page === 0 && (
              <aside>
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
                <button onClick={() => edit({ kind: "productions", item: x })}>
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
            {[...active, ...events.filter((e) => e.end)].map((e) =>
              incident(e),
            )}
            {!events.length && <p>Keine Störungen erfasst.</p>}
          </section>
        )}
      </main>
      {editor && (
        <div className="overlay">
          <form onSubmit={submit}>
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
                defaultValue={editor.item?.name}
                name="name"
              />
            </label>
            {editor.kind === "devices" && (
              <>
                <div className="pair">
                  <label>
                    Gewerk
                    <input required name="trade" defaultValue={d?.trade} />
                  </label>
                  <label>
                    Standort
                    <input
                      required
                      name="location"
                      defaultValue={d?.location}
                    />
                  </label>
                  <label>
                    IPv4-Adresse
                    <input required name="host" defaultValue={d?.host} />
                  </label>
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
                </div>
                <label>
                  Prüfung
                  <select name="adapter" defaultValue={d?.adapter}>
                    {s.adapters
                      .filter((a) => (a === "Demo") === !!p.demo)
                      .map((a) => (
                        <option key={a}>{a}</option>
                      ))}
                  </select>
                </label>
                <small>
                  Ping prüft das Netz, TCP zusätzlich den Port. Der
                  Betriebszustand bleibt ohne Gerätedaten unbekannt.
                </small>
                <label>
                  Abhängig von
                  <select name="dependency" defaultValue={d?.dependency ?? ""}>
                    <option value="">Keinem Gerät</option>
                    {ds
                      .filter((x) => x.id !== d?.id)
                      .map((x) => (
                        <option key={x.id} value={x.id}>
                          {x.name}
                        </option>
                      ))}
                  </select>
                </label>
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
createRoot(document.getElementById("root")!).render(<App />);
