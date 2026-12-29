import React, { useState, useEffect } from "react";
import type { Device, Production } from "./main";
import "./show.css";
import { QLabAccess } from "./QLabAccess";

const qlab = "QLab OSC",
  ma = "grandMA3 OSC",
  art = "ArtTimeCode",
  midi = "MIDI-Timecode";
type Source = { uid: string; name: string };
type Frame = {
  id: number;
  name: string;
  metrics: Record<string, unknown>;
  difference?: {
    id: number;
    name: string;
    frames: number;
    ms: number;
    dt: number;
  };
};
const stamp = (t: unknown) =>
  typeof t === "number"
    ? new Date(t * 1000).toLocaleTimeString("de-DE", {
        hour12: false,
        fractionalSecondDigits: 3,
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "—";

function MidiSources({ uid }: { uid: string }) {
  const [list, sources] = useState<Source[]>([]);
  const [text, info] = useState("");
  const [value, set] = useState(uid);
  async function load() {
    info("Abfrage läuft …");
    try {
      const data = await (
        await fetch("/api/show/midi", { cache: "no-store" })
      ).json();
      sources(data.sources);
      info(
        data.reason || (data.sources.length ? "" : "Keine Quellen verfügbar"),
      );
    } catch {
      info("Quellenabfrage fehlgeschlagen");
    }
  }
  return (
    <>
      <div className="pair">
        <label>
          CoreMIDI-UID
          <input
            name="opt.midi_uid"
            value={value}
            onChange={(e) => set(e.target.value)}
            pattern="-?[0-9]+"
            required
          />
        </label>
        <button type="button" onClick={load}>
          MIDI-Quellen laden
        </button>
      </div>
      {!!list.length && (
        <label>
          Quelle auf dem Server
          <select value={value} onChange={(e) => set(e.target.value)}>
            <option value="">Bitte auswählen</option>
            {list.map((x) => (
              <option key={x.uid} value={x.uid}>
                {x.name} · {x.uid}
              </option>
            ))}
          </select>
        </label>
      )}
      {text && <p role="status">{text}</p>}
    </>
  );
}

export function Fields({
  d,
  checks = d?.checks || [],
  local = false,
}: {
  d?: Device;
  checks?: string[];
  local?: boolean;
}) {
  const has = (key: string) => checks.includes(key);
  const field = (
    key: string,
    label: string,
    hint = "",
    required = false,
    port = false,
  ) => (
    <label>
      {label}
      <input
        name={"opt." + key}
        type={port ? "number" : "text"}
        min={port ? 1 : undefined}
        max={port ? 65535 : undefined}
        defaultValue={d?.options?.[key] || ""}
        placeholder={hint}
        required={required}
      />
    </label>
  );
  return (
    <>
      {has("Agent · grandMA3") && (
        <label>
          MA-Net3 · Standardgruppen
          <select name="opt.maNet" defaultValue={d?.options.maNet || "0"}>
            <option value="0">Aus</option>
            <option value="1">Showfile und Sessionverkehr mitlesen</option>
          </select>
        </label>
      )}
      {has("Agent · grandMA3") && (
        <label>
          System Monitor für ältere Agenten
          <select name="opt.maSysmon" defaultValue={d?.options.maSysmon || "0"}>
            <option value="0">Nur vom Agenten empfangen</option>
            <option value="1">Bei Agent 0.1/0.2 vom Haupt-Mac mitlesen</option>
          </select>
        </label>
      )}
      {has(qlab) && (
        <fieldset>
          <legend>QLab 5 · OSC über TCP</legend>
          <div className="pair">
            {field("qlab_port", "OSC-Port", "53000", false, true)}
            {field("qlab_workspace", "Workspace", "Name oder eindeutige ID")}
          </div>
          <p>
            Ohne Vorgabe wird nur ein einziger geöffneter Workspace automatisch
            gewählt.
          </p>
          {local && d?.host === "127.0.0.1" && d.checks.includes(qlab) ? (
            <QLabAccess key={JSON.stringify([d.id, d.options.qlab_port, d.options.qlab_workspace])} d={d} />
          ) : (
            <small>Passcode für 127.0.0.1 als lokaler Administrator in der aktiven Produktion nach dem Speichern hinterlegen.</small>
          )}
        </fieldset>
      )}
      {(has(art) || has(ma) || checks.some(x => x.startsWith("Agent · "))) && (
        <fieldset>
          <legend>Passiver UDP-Empfang</legend>
          {checks.some(x => x.startsWith("Agent · ")) && <p>Agent am Licht-Mac auf diese lokale IPv4 senden lassen · UDP 9031.</p>}
          <p>
            {has(art)
              ? "Sender ist die IP des Converters. Als Empfangsziel die lokale IP für Unicast oder die Broadcast-Adresse des Netzes wählen."
              : "Nur eine freie lokale Empfangsadresse verwenden."}
          </p>
          {field(
            "listen_ip",
            has(art)
              ? "Empfangsziel · IPv4 oder Broadcast"
              : "Lokale IPv4 des Servers",
            "",
            true,
          )}
          {has(art) &&
            field("art_stream", "ArtTimeCode · Stream-ID (0–255)", "0")}
          {has(ma) &&
            field("ma_port", "grandMA3 · lokaler UDP-Port", "", true, true)}
        </fieldset>
      )}
      {has(midi) && (
        <fieldset>
          <legend>MIDI-Timecode</legend>
          <MidiSources uid={d?.options?.midi_uid || ""} />
        </fieldset>
      )}
      {(has(art) || has(midi)) &&
        field(
          "tc_group",
          "Vergleichsgruppe · nur für denselben Zeitbezug",
          "Leer lassen für Einzelanzeige",
        )}
    </>
  );
}

function details(m: Record<string, unknown>, key: string) {
  const value = m[key];
  if (value === undefined || value === null) return null;
  return (
    <div key={key}>
      <dt>{key}</dt>
      <dd>
        {Array.isArray(value) ? value.join(" · ") || "Keine" : String(value)}
      </dd>
    </div>
  );
}

function MonitorHistory({ data, via }: { data: Record<string, string>; via: string }) {
  const title = "MA System Monitor · " + via;
  if (data.monitor !== "received") {
    return (
      <section className="maHistory">
        <strong>{title}</strong>
        <p>{data.monitor === "missing" ? "MA Terminal 2.5.1.1 oder Signatur prüfen" :
          data.monitor === "off" ? "Am Agenten deaktiviert" : "Warte auf Protokoll"}</p>
      </section>
    );
  }
  const descriptions: Record<string, string> = {
    in: "Benutzer angemeldet", out: "Benutzer abgemeldet",
    starter: "DMX-key starter verbunden", connected: "DMX-Key verbunden",
    disconnected: "DMX-Key getrennt", "Show loaded": "Geladen",
    "No show": "Keine Show", "Show loading": "Laden", "Show saving": "Speichern",
  };
  function row(key: string, label: string, fixed?: string) {
    const raw = data[key];
    if (!raw) return null;
    const value = raw.slice(9);
    const [slot, count] = value.split(" ");
    const text = key === "jump" ? count + " insgesamt · zuletzt Slot " + slot :
      key === "session" ? value : fixed ?? descriptions[value] ?? value;
    return (
      <div key={key}>
        <dt>{label}</dt>
        <dd>{text} <time>{raw.slice(0, 8)}</time></dd>
      </div>
    );
  }
  return (
    <section className="maHistory">
      <strong>{title}</strong>
      <p>Letzte protokollierte Ereignisse · Uhrzeit des Licht-Macs</p>
      <dl>
        {row("session", "Session-Name")}
        {row("login", "Session")}
        {row("show", "Show")}
        {row("key", "MA-Hardware")}
        {row("parameters", "Parameterzahl")}
        {row("jump", "Timecode-Sprünge")}
        {row("loss", "DMX-Empfang", "Verlust gemeldet")}
        {row("network", "MA-Net", "Netzwerkhinweis")}
        {row("lua", "Lua", "Fehler protokolliert")}
      </dl>
      <small>Historie des System Monitors. Aktuelle Session-Rolle und DMX-Ausgabe bleiben ungeprüft.</small>
    </section>
  );
}

function Station({ info }: { info: Record<string, string> }) {
  const admin = info.admin === "ok";
  return (
    <section className="maHistory">
      <strong>MA-Net3 · Live</strong>
      <dl>
        <div><dt>Showfile</dt><dd>{admin ? info.show || "Kein Name" : "Unbekannt"}</dd></div>
        {admin && <div><dt>Session</dt><dd>{info.session || "—"}</dd></div>}
        <div><dt>Stationsmeldung</dt><dd className={info.admin}>
          {admin ? "Empfangen" : info.admin === "missing" ? "Empfang nicht verfügbar" :
            info.admin === "warning" ? "Ausgeblieben" : "Noch keine Meldung"}
        </dd></div>
        <div><dt>Sessionverkehr</dt><dd className={info.traffic}>
          {info.traffic === "ok" ? "Aktiv" : info.traffic === "warning" ? "Unterbrochen" : "Unbekannt"}
        </dd></div>
      </dl>
      <small>Standardgruppe · keine Aussage zur Masterrolle</small>
    </section>
  );
}

function Playback({ d, name }: { d: Device; name: string }) {
  const result = d.results[name],
    m = result?.metrics || {};
  if (name.startsWith("Agent · ")) {
    const live = !d.stale && !d.maintenance && result?.communication === "ok";
    return (
      <article>
        <small>{name} · {stamp(result?.stamp)}</small>
        <h3>{d.name}</h3>
        <strong className={live ? result.operation : "unknown"}>
          {d.maintenance ? "Wartung" : d.stale ? "Veraltet" :
            String((live && m.Agent) || m.Hinweis || "Kein Agentensignal")}
        </strong>
        <p>{name.endsWith("Key") ? "USB-Präsenz · keine Aussage zur DMX-Ausgabe" : "Prozess am Licht-Mac"}</p>
        {live && m.maNet && typeof m.maNet === "object" ? (
          <Station info={m.maNet as Record<string, string>} />
        ) : null}
        {live && m.sysmon && typeof m.sysmon === "object" ? (
          <MonitorHistory data={m.sysmon as Record<string, string>} via={String(m.sysmonVia)} />
        ) : null}
      </article>
    );
  }
  const current =
    !d.stale && !d.maintenance && result?.communication === "ok" && !m.Hinweis;
  return (
    <article>
      <small>
        {name} · {stamp(result?.stamp)}
      </small>
      <h3>{d.name}</h3>
      <span className={current ? "ok" : "unknown"}>
        {d.maintenance
          ? "Wartung"
          : d.stale
            ? "Veraltet"
            : current
              ? name === ma
                ? "Heartbeat empfangen"
                : "Antwort empfangen"
              : String(m.Hinweis || "Keine aktuellen Daten")}
      </span>
      {name === qlab ? (
        <dl>
          {[
            "Workspaces",
            "Workspace",
            "Aktive Cue-Liste",
            "Anzahl laufender Cues",
            "Laufende Cues",
            "Nächste Cue",
            "Name am Playhead",
          ].map((key) => details(m, key))}
        </dl>
      ) : (
        <dl>
          <div>
            <dt>Sequenz</dt>
            <dd>{String(m.sequence || "—")}</dd>
          </div>
          <div>
            <dt>Aktive Cue</dt>
            <dd>{String(m.cue || "—")}</dd>
          </div>
          <div>
            <dt>Letzter Heartbeat</dt>
            <dd>{stamp(m.received)}</dd>
          </div>
        </dl>
      )}
    </article>
  );
}

export default function Show({ p, ds }: { p: Production; ds: Device[] }) {
  const tracks = ds.flatMap((d) =>
    [art, midi]
      .filter((name) => d.checks.includes(name))
      .map((name) => ({ d, name })),
  );
  const playback = ds.flatMap((d) =>
    [qlab, ma, "Agent · grandMA3", "Agent · DMX-Key"]
      .filter((name) => d.checks.includes(name))
      .map((name) => ({ d, name })),
  );
  const [frames, set] = useState<Frame[] | null>(null);
  const active = !!tracks.length && p.mode === "active" && !p.demo;
  useEffect(() => {
    set(null);
    if (!active) return;
    let alive = true,
      timer: number;
    let stop = new AbortController();
    async function read() {
      if (!document.hidden) {
        stop = new AbortController();
        const abort = window.setTimeout(() => stop.abort(), 2500);
        try {
          const res = await fetch("/api/show/timecode/" + p.id, {
            cache: "no-store",
            signal: stop.signal,
          });
          if (!res.ok) throw Error();
          const data = await res.json();
          if (alive) set(data);
        } catch {
          if (alive) set(null);
        } finally {
          clearTimeout(abort);
        }
      }
      if (alive) timer = window.setTimeout(read, 500);
    }
    read();
    return () => {
      alive = false;
      stop.abort();
      clearTimeout(timer);
    };
  }, [p.id, active]);
  return (
    <section className="swShow">
      <h2>Timecode</h2>
      <p>
        Timecode-Bedarf {p.ops.demand ? "aktiv" : "aus"} · Im Phasenmenü
        schalten. Geplante Pausen über die Erwartung „Timecode bei Bedarf“
        berücksichtigen.
      </p>
      {!tracks.length && (
        <p>
          Am Zeitgeber unter „Geräte“ MIDI-Timecode oder ArtTimeCode aktivieren.
          Für den Vergleich dieselbe Vergleichsgruppe hinterlegen.
        </p>
      )}
      <div className="showGrid">
        {tracks.map(({ d, name }) => {
          const row = frames?.find((x) => x.id === d.id && x.name === name);
          const m = row?.metrics || {},
            diff = row?.difference;
          const fresh =
            active && !d.stale && !d.maintenance && !m.Hinweis && !!m.timecode;
          const condition = d.maintenance
            ? "Wartung"
            : !active
              ? "Inaktiv"
              : d.stale
                ? "Veraltet"
                : !frames
                  ? "Kein Live-Abruf"
                  : !fresh
                    ? m.lost && d.timecodeLabel === "Signalverlust"
                      ? "Signalverlust"
                      : String(m.Hinweis || "Keine Messung")
                    : m.running === "true"
                      ? "Läuft"
                      : m.running === "false"
                        ? "Stillstand"
                        : "Empfang";
          return (
            <article key={d.id + name}>
              <small>
                {name} ·{" "}
                {name === art
                  ? (d.host || "—") + " → " + (d.options.listen_ip || "—")
                  : "UID " + (d.options.midi_uid || "—")}
              </small>
              <h3>{d.name}</h3>
              <output className={fresh ? "" : "unknown"}>
                {String(m.timecode || "––:––:––:––")}
              </output>
              <div className="showLine">
                <b
                  className={
                    condition === "Läuft"
                      ? "ok"
                      : condition === "Stillstand"
                        ? "warning"
                        : condition === "Signalverlust"
                          ? "error"
                          : d.maintenance
                            ? "maintenance"
                            : "unknown"
                  }
                >
                  {condition}
                </b>
                <span>
                  {String(m.fps || "—")} fps {m.drop ? "DF" : ""}
                </span>
              </div>
              <dl>
                <div>
                  <dt>Letzter Empfang</dt>
                  <dd>{stamp(m.received)}</dd>
                </div>
                <div>
                  <dt>Unterbrechungen</dt>
                  <dd>{String(m.gaps ?? "—")}</dd>
                </div>
                {!!m.jump && (
                  <div>
                    <dt>{String(m.jump)}</dt>
                    <dd>{stamp(m.jumped)}</dd>
                  </div>
                )}
                {name === midi && typeof m.correction === "number" && (
                  <div>
                    <dt>MTC-Format</dt>
                    <dd>{m.correction ? "Quarter Frame" : "Full Frame"}</dd>
                  </div>
                )}
              </dl>
              {diff && fresh ? (
                <div className="showDiff">
                  Gegenüber {ds.find((x) => x.id === diff.id)?.name} ·{" "}
                  {diff.name}
                  <strong>
                    ≈ {diff.frames} Frames / {diff.ms} ms
                  </strong>
                  Empfangsabstand {diff.dt} ms
                </div>
              ) : (
                <small>
                  {d.options.tc_group
                    ? "Gruppe " +
                      d.options.tc_group +
                      " · Referenz oder kein Vergleich möglich"
                    : "Einzelanzeige"}
                </small>
              )}
            </article>
          );
        })}
      </div>
      {!!tracks.length && (
        <p>
          Anzeige des letzten Rohwerts, zwei Abfragen pro Sekunde. Vergleich bei
          gleicher Rate und laufendem Code. Quarter Frames werden um zwei Frames
          korrigiert. Die Restunsicherheit durch Netzlaufzeit, MIDI-Puffer und
          Abtastung ist unbekannt. Keine Aussage über Bildsynchronität.
        </p>
      )}
      <h2>QLab &amp; grandMA3</h2>
      {!playback.length && (
        <p>
          Für den Licht-Mac die Agent-Prüfungen wählen. Nur Sequenz und Cue benötigen den optionalen OSC-Export.
        </p>
      )}
      <div className="showGrid playback">
        {playback.map(({ d, name }) => (
          <Playback key={d.id + name} name={name} d={d} />
        ))}
      </div>
    </section>
  );
}
