import React, { useEffect, useState } from "react";
import {
  ChevronRight,
  MonitorCheck,
  Network,
  Radio,
  ScanLine,
  ScreenShare,
} from "lucide-react";
import type { Device, Production } from "./main";
import "./video.css";

const decoder = (d: Device) =>
  d.checks.find((c) => ["BirdDog", "Magewell"].includes(c));
type M = Record<string, unknown>;
const current = (d: Device, c: string) =>
  d.stale || d.maintenance ? undefined : d.results[c];
function diagnostics(d: Device) {
  const r = current(d, "NDI-Multiview");
  return r?.communication === "ok" ? r.metrics : {};
}
function deviceStatus(d: Device) {
  return d.stale
    ? "Messung veraltet"
    : d.maintenance
      ? "Wartung"
      : d.status === "unconfigured"
        ? "Nicht konfiguriert"
        : undefined;
}
function stamp(n?: number) {
  return n ? new Date(n * 1000).toLocaleTimeString("de-DE") : undefined;
}
function notice(m: M) {
  return [m.Hinweis, ...(Array.isArray(m.Meldungen) ? m.Meldungen : [])]
    .filter(Boolean)
    .map(String)
    .join(" · ");
}
function Info({ items }: { items: [string, unknown][] }) {
  return (
    <dl>
      {items
        .filter(([, v]) => v !== undefined && v !== null && v !== "")
        .map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{String(v)}</dd>
          </div>
        ))}
    </dl>
  );
}
export function Fields({
  d,
  via,
  onVia,
  checks = d?.checks,
}: {
  d?: Device;
  checks?: string[];
  via?: string;
  onVia?: (v: string) => void;
}) {
  const isDecoder = checks?.some((c) => ["BirdDog", "Magewell"].includes(c));
  const multi = checks?.includes("NDI-Multiview");
  const o = d?.options || {};
  return (
    <>
      {multi && (
        <fieldset>
          <legend>NDI-Multiview</legend>
          <label>
            Diagnose
            <select name="opt.ndiExport" defaultValue={o.ndiExport || "0"}>
              <option value="0">Aus</option>
              <option value="1">Lokalen Status lesen</option>
            </select>
          </label>
          <small>
            Erfordert die freigegebene lokale Multiview-API. Keine Vorschau und
            keine weiteren NDI-Empfänger.
          </small>
        </fieldset>
      )}
      {isDecoder && (
        <fieldset>
          <legend>Decoder und Signalweg</legend>
          <label>
            Diagnosequelle
            <select
              name="opt.decoderVia"
              value={via ?? o.decoderVia ?? "api"}
              onChange={(e) => onVia?.(e.target.value)}
            >
              <option value="api">Geräte-API</option>
              <option value="companion">Vorhandene Companion-Instanz</option>
            </select>
          </label>
          <small>
            Direkt über HTTP · Magewell Port 80, BirdDog Port 8080. Für
            Companion das Instanzlabel angeben.
          </small>
          <label>
            Sollquelle (exakter NDI-Name)
            <input
              name="opt.ndiSource"
              maxLength={150}
              defaultValue={o.ndiSource}
            />
          </label>
          <label>
            Sollauflösung (Breite x Höhe)
            <input
              name="opt.ndiSize"
              placeholder="1920x1080"
              pattern="[1-9][0-9]{0,4}x[1-9][0-9]{0,4}"
              defaultValue={o.ndiSize}
            />
          </label>
          <label>
            Sollbildrate (fps)
            <input
              name="opt.ndiFps"
              type="number"
              step="0.001"
              min={1}
              max={240}
              defaultValue={o.ndiFps}
            />
          </label>
        </fieldset>
      )}
      {(isDecoder || d?.source) && (
        <label>
          Zielgerät am Ausgang
          <input
            name="opt.ndiTarget"
            maxLength={120}
            defaultValue={o.ndiTarget}
          />
        </label>
      )}
    </>
  );
}
function Confirm() {
  const [when, set] = useState(0);
  useEffect(() => {
    if (!when) return;
    const id = setTimeout(() => set(0), 600000);
    return () => clearTimeout(id);
  }, [when]);
  return when ? (
    <>
      <small className="ok">Sichtprüfung um {stamp(when / 1000)}</small>
      <button onClick={() => set(0)}>Zurücknehmen</button>
    </>
  ) : (
    <button onClick={() => set(Date.now())}>
      <MonitorCheck />
      Bild vor Ort bestätigen
    </button>
  );
}
function SourceCard({ d, targets }: { d: Device; targets: Device[] }) {
  const announcement = current(d, "NDI-Quelle");
  const online = announcement?.metrics.announced;
  const availability =
    typeof online === "boolean" ? (online ? "Online" : "Offline") : undefined;
  const r = current(d, "NDI-Multiview");
  const m = diagnostics(d);
  const sender =
    r?.signal === "ok"
      ? "Zähler steigt"
      : r?.signal === "error"
        ? "Kein Fortschritt"
        : r
          ? "Fortschritt offen"
          : "";
  return (
    <section>
      <div className="ndi-title">
        <Radio />
        <strong>{d.name}</strong>
      </div>
      <small className={availability ? (online ? "ok" : "error") : undefined}>
        {deviceStatus(d) || availability || sender || "Unbekannt"}{" "}
        {stamp(announcement?.stamp ?? r?.stamp)}
      </small>
      <Info
        items={[
          ["NDI-Name", m.senderSource || d.options.ndiName],
          ["Bonjour", announcement?.metrics.Hinweis],
          ["Sendeframes", m.frames],
          ["Soll-fps", m.targetFps],
          ["Framealter · s", m.frameAge],
          [
            "Sichtbare Quellen",
            Array.isArray(m.visible) ? m.visible.length : undefined,
          ],
        ]}
      />
      {targets.map((target) => (
        <div key={target.id} className="ndi-target">
          <span>{target.name}</span>
          <span
            className={
              target.ndiRoute?.state === "Kein Signal"
                ? "error"
                : target.ndiRoute?.state === "Ausgewählt"
                  ? "unknown"
                  : "ok"
            }
          >
            {target.ndiRoute?.state}
          </span>
        </div>
      ))}
      {r && notice(r.metrics) && (
        <small className="warning">{notice(r.metrics)}</small>
      )}
    </section>
  );
}

function Route({
  p,
  ds,
  d,
  visibility,
}: {
  p: Production;
  ds: Device[];
  d: Device;
  visibility: M[];
}) {
  const planned = ds.find((x) => x.id === d.source);
  const route = d.ndiRoute;
  const source = ds.find((x) => x.id === route?.id);
  const sw = ds.find((x) => x.id === d.switch);
  const segment = p.settings.networks.find((x) => x.name === d.segment);
  const portData = sw && current(sw, "M4250")?.metrics.ports;
  const link = Array.isArray(portData)
    ? portData.find((x) => x.number === Number(d.switch_port))?.link
    : undefined;
  const adapter = decoder(d);
  const r = adapter ? current(d, adapter) : undefined;
  const m = r?.metrics || {},
    o = d.options;
  const selected =
    p.mode === "active" &&
    r?.communication === "ok" &&
    typeof m.source === "string"
      ? m.source
      : undefined;
  const name = source?.options.ndiName || selected;
  const visible =
    name &&
    visibility.some(
      (m) => Array.isArray(m.visible) && m.visible.includes(name),
    );
  const frames =
    name &&
    visibility.some(
      (m) => Array.isArray(m.inputs) && m.inputs.some((x) => x.source === name),
    );
  const api =
    r?.communication === "ok"
      ? "Verbunden"
      : r?.communication === "error"
        ? "Verbindungsfehler"
        : "Offen";
  const key = JSON.stringify([
    p.id,
    p.mode,
    p.ops.active,
    p.ops.since,
    d.id,
    d.source,
    d.switch,
    d.switch_port,
    d.host,
    d.instance,
    o.ndiSource,
    o.ndiTarget,
    selected,
    d.signal,
    d.maintenance,
    d.stale,
    m.output,
    link,
  ]);
  const message = notice(m);
  return (
    <section className="ndi-route">
      <div>
        <div className="ndi-title">
          <Radio />
          Quelle
        </div>
        <strong>{route?.name || selected || "Keine aktuelle Meldung"}</strong>
        {route && (
          <small
            className={
              route.state === "Kein Signal"
                ? "error"
                : route.state === "Ausgewählt"
                  ? "unknown"
                  : "ok"
            }
          >
            {route.state}
          </small>
        )}
        {route?.ambiguous && (
          <small className="warning">Quellname mehrdeutig</small>
        )}
        {planned && source && planned.id !== source.id && (
          <small className="warning">Abweichung vom Plan</small>
        )}
        <Info
          items={[
            ["Geplant", planned?.name],
            ["Soll", o.ndiSource],
            [
              "Sichtbarkeit",
              source?.observation === "Online" ||
              source?.failureDetail === "Offline"
                ? source.observation || source.failureDetail
                : visible
                  ? "In Multiview sichtbar"
                  : "Ungeprüft",
            ],
            ["Frames in Multiview", frames ? "Zuletzt empfangen" : undefined],
            [
              "Sender",
              source && current(source, "NDI-Multiview")?.signal === "ok"
                ? "Zähler steigt"
                : undefined,
            ],
          ]}
        />
      </div>
      <ChevronRight />
      <div>
        <div className="ndi-title">
          <Network />
          Netzwerk
        </div>
        <strong>{d.segment || "Ohne Zuordnung"}</strong>
        <Info
          items={[
            ["VLAN", segment?.vlan],
            ["Switch", sw?.name],
            ["Port", d.switch_port],
            [
              "Link",
              link === 1 ? "Aktiv" : link === 2 ? "Getrennt" : "Ungeprüft",
            ],
            ["RX · kbit/s", m.rxKbps],
          ]}
        />
      </div>
      <ChevronRight />
      <div>
        <div className="ndi-title">
          <ScanLine />
          Decoder
        </div>
        <strong>{d.name}</strong>
        <small>
          {deviceStatus(d) ||
            (o.decoderVia === "companion" ? "Companion" : "API") +
              " · " +
              api}{" "}
          {stamp(r?.stamp)}
        </small>
        <Info
          items={[
            [
              "Ping",
              current(d, "Ping")?.network === "ok"
                ? "Erreichbar"
                : current(d, "Ping")?.network === "error"
                  ? "Keine Antwort"
                  : undefined,
            ],
            ["Auswahl", selected || "Unbekannt"],
            [
              "Empfangsstatus",
              m.connected === true
                ? "Verbunden / aktiv"
                : m.connected === false
                  ? "Inaktiv"
                  : undefined,
            ],
            [
              "Eingang",
              r?.signal === "error"
                ? "Kein Signal"
                : r?.signal === "ok"
                  ? "Videodaten"
                  : "Ungeprüft",
            ],
            ["Format", m.resolution],
            ["fps", m.fps],
            ["Halbbilder/s", m.fieldRate],
            ["Video · kbit/s", m.videoKbps],
            ["Bitrate laut Gerät", m.bandwidth],
            ["Aussetzer", m.dropped],
          ]}
        />
        {message && (
          <small
            className={
              r?.operation === "error" || r?.communication === "error"
                ? "error"
                : "warning"
            }
          >
            {message}
          </small>
        )}
        {r && (
          <details>
            <summary>Gerätedaten</summary>
            <Info
              items={[
                ["Name", m.name],
                ["Modell", m.model],
                ["Firmware", m.firmware],
                ["Temperatur · °C", m.temperature],
                ["Laufzeit · s", m.uptime],
                ["Sollformat", o.ndiSize],
                ["Soll-fps", o.ndiFps],
              ]}
            />
          </details>
        )}
      </div>
      <ChevronRight />
      <div>
        <div className="ndi-title">
          <ScreenShare />
          Zielgerät
        </div>
        <strong>{o.ndiTarget || "Nicht zugeordnet"}</strong>
        <Info
          items={[
            [
              "Decoderausgang",
              m.output === "connected"
                ? "Verbunden"
                : m.output === "active"
                  ? "Aktiv"
                  : m.output === "unconnected"
                    ? "Nicht verbunden"
                    : m.output,
            ],
            ["Bild am Ziel", "Nur vor Ort prüfbar"],
          ]}
        />
        {o.ndiTarget && p.mode === "active" && !d.maintenance && (
          <Confirm key={key} />
        )}
      </div>
    </section>
  );
}
export default function Video({
  p,
  ds,
  sourcesOnly = false,
}: {
  p: Production;
  ds: Device[];
  sourcesOnly?: boolean;
}) {
  const sources = ds.filter(
    (d) => d.kind === "Netzwerkstream" || d.checks.includes("NDI-Multiview"),
  );
  const visibility = sources.map(diagnostics);
  const receivers = ds.filter(
    (d) =>
      decoder(d) ||
      /^(BirdDog PLAY|Magewell Pro Convert)/i.test(d.name) ||
      sources.some((x) => x.id === d.source),
  );
  return (
    <div className="ndi-page">
      <h2>
        Quellen und Sender <small>{sources.length}</small>
      </h2>
      {sources.length ? (
        <div className="ndi-sources">
          {sources.map((d) => (
            <SourceCard
              key={d.id}
              d={d}
              targets={receivers.filter((x) => x.ndiRoute?.id === d.id)}
            />
          ))}
        </div>
      ) : (
        <small>
          Decoder melden ihre Auswahl automatisch. Für die Zuordnung eine
          NDI-Quelle mit Sendernamen anlegen.
        </small>
      )}
      {!sourcesOnly && (
        <>
          {" "}
          <h2>
            Signalwege <small>{receivers.length}</small>
          </h2>
          <small>
            Die Quelle folgt der Decoder-API. Die geplante Zuordnung bleibt
            erhalten. StageWatch öffnet keine weiteren Streams.
          </small>
          {receivers.map((d) => (
            <Route key={d.id} {...{ d, ds, p, visibility }} />
          ))}
          {receivers.length > 0 && (
            <small>
              Für die Sichtprüfung das Zielgerät hinterlegen. Die manuelle
              Bestätigung gilt nur in dieser Ansicht für maximal zehn Minuten
              und endet bei Phasenwechsel.
            </small>
          )}
        </>
      )}{" "}
    </div>
  );
}
