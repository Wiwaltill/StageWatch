import { Overlay } from "./Overlay";
import { desktop, native, useCommand } from "./Desktop";
import { useEffect, useRef, useState } from "react";
import type { Device, Production, State, EventRow } from "./main";
import "./alarm.css";
const names: Record<string, string> = {
  critical: "Kritischer Fehler",
  error: "Fehler",
  warning: "Warnung",
  info: "Information",
  offline: "Serververbindung verloren",
  multi: "Mehrfachausfall",
};
const initial = {
  volume: 0.12,
  levels: ["error", "critical"],
  repeat: 60,
  static: false,
  quiet: false,
};
const dt = (s: number) => new Date(s * 1000).toLocaleString("de-DE");
function beep(ctx: AudioContext, level: string, volume: number) {
  const tones: Record<string, number[]> = {
    info: [440],
    warning: [620, 620],
    error: [730, 450],
    critical: [810, 990, 810],
  };
  (tones[level] || tones.critical).forEach((hz, i) => {
    const osc = ctx.createOscillator(),
      gain = ctx.createGain(),
      start = ctx.currentTime + i * 0.24;
    osc.frequency.value = hz;
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(volume * 0.25, start + 0.02);
    gain.gain.linearRampToValueAtTime(0, start + 0.19);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(start);
    osc.stop(start + 0.2);
  });
}
type Props = {
  p: Production;
  ds: Device[];
  s: State;
  events: EventRow[];
  live: boolean;
  request: (url: string, data?: object) => Promise<unknown>;
  viewOnly: boolean;
};
export default function Alarm({
  p,
  ds,
  s,
  events,
  live,
  request,
  viewOnly,
}: Props) {
  const [cfg, set] = useState<typeof initial>(() => {
    try {
      return { ...initial, ...JSON.parse(localStorage.swalarm || "{}") };
    } catch {
      return initial;
    }
  });
  const [settings, change] = useState(false),
    [test, simulate] = useState(""),
    [index, select] = useState(0),
    [details, expand] = useState(false),
    [deviceId, inspect] = useState<number>(),
    [seconds, tick] = useState(0),
    [sound, unlock] = useState("Aus");
  useCommand((a) => {
    if (a === "alarm") change(true);
  });
  const audio = useRef<AudioContext | null>(null),
    played = useRef(new Map<number, number>());
  useEffect(
    () => () => {
      audio.current?.close();
    },
    [],
  );
  useEffect(() => {
    localStorage.swalarm = JSON.stringify(cfg);
  }, [cfg]);
  useEffect(() => {
    tick(0);
    if (!live || test === "offline") {
      const start = Date.now(),
        timer = setInterval(
          () => tick(Math.floor((Date.now() - start) / 1000)),
          1000,
        );
      return () => clearInterval(timer);
    }
  }, [live, test]);
  async function enable() {
    try {
      const ctx = audio.current ?? new AudioContext();
      audio.current = ctx;
      const update = () =>
        unlock(ctx.state === "running" ? "Freigegeben" : "Blockiert");
      ctx.onstatechange = update;
      update();
      await ctx.resume();
      update();
    } catch {
      unlock("Blockiert");
    }
  }
  const phase = p.ops.plan.phases.find((x) => x.id === p.ops.active)!;
  const active = events.filter((e) => !e.end);
  const affected = (d?: Device) =>
    ds.filter((x) => d && x.blocked.includes(d.name));
  const relevant = events.filter((e) => {
    const a = ds.find((x) => x.id === e.device)?.alerts || "all";
    return (
      !e.ack &&
      (!e.end ||
        (e.level === "critical" && !e.closure?.includes("Phasenwechsel"))) &&
      !(e.mute > s.now) &&
      a !== "off" &&
      (a === "all" || ["critical", "error"].includes(e.level))
    );
  });
  const rank = ["critical", "error", "warning", "info"];
  const sorted = relevant.sort(
    (a, b) =>
      rank.indexOf(a.level) - rank.indexOf(b.level) ||
      affected(ds.find((x) => x.id === b.device)).length -
        affected(ds.find((x) => x.id === a.device)).length,
  );
  const critical = sorted.filter((x) => x.level === "critical");
  const [minimized, minimize] = useState<number[]>([]);
  const collapsed = critical.length > 0 && critical.every((e) => minimized.includes(e.id));
  const current = critical[index % critical.length] || sorted[0];
  const trial = !!test && !critical.length,
    level = trial ? (test === "multi" ? "critical" : test) : current?.level;
  const device = ds.find((x) => x.id === current?.device);
  const muted = cfg.quiet || !phase.sound || !live;
  useEffect(() => {
    if (desktop || muted || !audio.current || sound !== "Freigegeben") return;
    const due = sorted.filter(
      (x) =>
        cfg.levels.includes(x.level) &&
        (!played.current.has(x.id) ||
          (x.level === "critical" &&
            cfg.repeat > 0 &&
            s.now - played.current.get(x.id)! >= cfg.repeat)),
    );
    if (due.length) {
      beep(audio.current, due[0].level, cfg.volume);
      for (const x of due) played.current.set(x.id, s.now);
    }
    for (const k of played.current.keys())
      if (!sorted.some((x) => x.id === k)) played.current.delete(k);
  }, [s.now, sound, muted, sorted, cfg]);
  const count = active.filter((e) => e.level === "critical").length;
  const quit = () => simulate("");
  return (
    <>
      {settings && (
        <Overlay className="alarmSettings" close={() => change(false)}>
          <section className="alarmCard">
            <div className="row">
              <h2 className="grow">
                {desktop ? "Alarme dieses Mac" : "Alarme dieses Browsers"}
              </h2>
              <button onClick={() => change(false)}>Schließen</button>
            </div>
            <small>
              Phase {phase.name} · Töne{" "}
              {phase.sound ? "erlaubt" : "deaktiviert"}{" "}
              {!desktop && " · Audio " + sound}
            </small>
            {desktop ? (
              <button
                onClick={() => {
                  change(false);
                  native("preferences");
                }}
              >
                Ton und Darstellung in den Mac-Einstellungen
              </button>
            ) : (
              <>
                {" "}
                <div className="views">
                  <button onClick={enable}>Ton freigeben</button>
                  <button
                    onClick={() => {
                      audio.current?.close();
                      audio.current = null;
                      unlock("Aus");
                    }}
                  >
                    Ton aus
                  </button>
                  <label>
                    <input
                      type="checkbox"
                      checked={cfg.quiet}
                      onChange={(e) => set({ ...cfg, quiet: e.target.checked })}
                    />{" "}
                    Lokal stumm
                  </label>
                </div>
                <label>
                  Lautstärke {Math.round(cfg.volume * 100)} %{" "}
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step=".01"
                    value={cfg.volume}
                    onChange={(e) => set({ ...cfg, volume: +e.target.value })}
                  />
                </label>
                <div className="views">
                  {rank.map((k) => (
                    <label key={k}>
                      <input
                        type="checkbox"
                        checked={cfg.levels.includes(k)}
                        onChange={(e) =>
                          set({
                            ...cfg,
                            levels: e.target.checked
                              ? [...cfg.levels, k]
                              : cfg.levels.filter((x) => x !== k),
                          })
                        }
                      />
                      {names[k]}
                    </label>
                  ))}
                </div>
                <label>
                  Kritisch wiederholen (s, 0 = aus){" "}
                  <input
                    type="number"
                    min={0}
                    value={cfg.repeat}
                    onChange={(e) =>
                      set({ ...cfg, repeat: Math.max(0, +e.target.value) })
                    }
                  />
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={cfg.static}
                    onChange={(e) => set({ ...cfg, static: e.target.checked })}
                  />{" "}
                  Statischer Rand
                </label>
              </>
            )}
            <h2>Lokaler Test · ohne Protokoll</h2>
            <small>
              Test gibt bei freigegebenem Ton auch außerhalb der Phase ein
              kurzes Signal aus. Audio-Routing vorher prüfen.
            </small>
            <div className="views">
              {Object.entries(names).map(([k, v]) => (
                <button
                  key={k}
                  onClick={() => {
                    simulate(k);
                    change(false);
                    if (desktop) native("testSound");
                    else if (
                      sound === "Freigegeben" &&
                      !cfg.quiet &&
                      audio.current
                    )
                      beep(audio.current, k, cfg.volume);
                  }}
                >
                  {v}
                </button>
              ))}
            </div>
          </section>
        </Overlay>
      )}
      {!live || (trial && test === "offline") ? (
        <div className="lost" role="alert">
          {!live ? "" : "TEST · "}
          {s.healthy === false
            ? "Prüfschleife gestört"
            : "Serververbindung verloren"}{" "}
          · Letzter Stand {dt(s.now)} · {seconds} s ·{" "}
          {s.healthy === false ? "Daten unsicher" : "Wiederverbindung läuft"}{" "}
          {live && <button onClick={quit}>Test beenden</button>}
        </div>
      ) : (
        <>
          {level && (
            <div className={"edge " + level + (cfg.static ? " static" : "")} />
          )}
          {level === "critical" && !collapsed ? (
            <Overlay className="criticalOverlay" close={() => trial ? quit() : minimize(critical.map((e) => e.id))}>
              <section
                className="alarmCard"
                role="alertdialog"
                aria-label="Kritische Störung"
              >
                <strong className="critical">
                  {trial ? "TEST · " : ""}Kritischer Fehler ·{" "}
                  {trial ? (test === "multi" ? 3 : 1) : critical.length}
                </strong>
                <h1>{trial ? "Testgerät" : current.name}</h1>
                {trial ? (
                  <p>
                    Simulierter Ausfall{" "}
                    {test === "multi" ? "mit zwei Folgegeräten" : ""}
                  </p>
                ) : (
                  <>
                    <p>
                      {device?.trade || "System"} ·{" "}
                      {device?.location || "Haupt-Mac"} · {current.reason}{" "}
                      {current.end ? " · Beendet" : ""}
                    </p>
                    <div>
                      Soll ·{" "}
                      {device?.assessment.rules
                        .map((r) =>
                          [s.labels[r.key], r.metric, r.value].join(" "),
                        )
                        .join(", ") || current.reason}
                    </div>
                    <div>
                      Ist · {device?.assessment.state || current.reason} ·{" "}
                      {device?.assessment.detail}
                    </div>
                    <div>
                      {dt(current.start)} ·{" "}
                      {(current.end || s.now) - current.start} s
                    </div>
                    <div>
                      Ursache · {device?.blocked.join(", ") || current.reason}
                    </div>
                    <div>
                      Folgegeräte ·{" "}
                      {affected(device)
                        .map((x) => x.name)
                        .join(", ") || "Keine bekannt"}
                    </div>
                    <small>
                      Letzter erfolgreicher Abruf ·{" "}
                      {device?.success ? dt(device.success) : "Unbekannt"}
                    </small>
                    {viewOnly && (
                      <p>
                        Quittierung durch Operator oder Administrator
                        erforderlich.
                      </p>
                    )}
                    {device && deviceId === device.id && (
                      <div className="alarmDevice">
                        <strong>
                          {device.name} · {device.kind}
                        </strong>
                        <p>
                          {device.host || device.instance || "Keine Adresse"} ·{" "}
                          {device.checks.join(", ")}
                        </p>
                        <p>
                          {device.segment || "Kein Netzwerk"} ·{" "}
                          {device.switch
                            ? ds.find((x) => x.id === device.switch)?.name
                            : "Kein Switch"}{" "}
                          {device.switch_port}
                        </p>
                        <p>
                          Abhängigkeiten ·{" "}
                          {ds
                            .filter((x) => device.dependencies.includes(x.id))
                            .map((x) => x.name)
                            .join(", ") || "Keine"}
                        </p>
                        {Object.entries(device.results).map(([name, r]) => (
                          <div key={name}>
                            {name} ·{" "}
                            {r.stamp ? dt(r.stamp) : "Messzeit unbekannt"} ·{" "}
                            {r.metrics.Hinweis
                              ? String(r.metrics.Hinweis)
                              : device.assessment.state}
                          </div>
                        ))}
                      </div>
                    )}
                    {details && (
                      <pre>{JSON.stringify(device?.results, null, 2)}</pre>
                    )}
                    <div className="views">
                      <button
                        disabled={viewOnly}
                        className="primary"
                        onClick={(event) => { if (event.detail <= 1) request("ack/" + current.id); }}
                      >
                        Quittieren
                      </button>
                      <button onClick={() => expand(!details)}>
                        {details ? "Details schließen" : "Details"}
                      </button>
                      <button
                        disabled={viewOnly}
                        onClick={() =>
                          request("mute/" + current.id + "?minutes=5")
                        }
                      >
                        5 min stumm
                      </button>
                      {device && (
                        <button
                          onClick={() =>
                            inspect(
                              deviceId === device.id ? undefined : device.id,
                            )
                          }
                        >
                          {deviceId === device.id
                            ? "Geräteansicht schließen"
                            : "Geräteansicht"}
                        </button>
                      )}
                      {critical.length > 1 && (
                        <button onClick={() => select(index + 1)}>
                          Weiter
                        </button>
                      )}
                    </div>
                  </>
                )}
                {trial && <button onClick={quit}>Test beenden</button>}
              </section>
            </Overlay>
          ) : (
            level && (
              <div className={"banner " + level}>
                {trial ? "TEST · " : ""}
                {collapsed && <button onClick={() => minimize([])}>Alarm öffnen</button>}
                {names[level]} ·{" "}
                {trial ? "Testgerät" : current.name + " · " + current.reason}
                {trial && <button onClick={quit}>Test beenden</button>}
              </div>
            )
          )}
        </>
      )}
    </>
  );
}
