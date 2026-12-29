import React from "react";
import { CircleDot, Clapperboard } from "lucide-react";
import type { Device, Production } from "./main";
import "./recording.css";

export function Fields({
  d,
  checks = d?.checks,
}: {
  d?: Device;
  checks?: string[];
}) {
  const iso = checks?.includes("ATEM ISO");
  if (!iso && !checks?.includes("ATEM")) return null;
  return (
    <fieldset>
      <legend>ATEM · Direktverbindung</legend>
      <small>
        IPv4-Adresse des Mischers angeben. Companion wird nur für die optionale Einrichtung benötigt. Programm und Vorschau melden die Auswahl. Ein
        anliegendes Bild ist damit noch ungeprüft.
      </small>
      {iso && (
        <>
          <label>
            Warnen unter (Minuten)
            <input
              name="opt.minMinutes"
              type="number"
              min={1}
              max={1440}
              defaultValue={d?.options.minMinutes || 10}
            />
          </label>
          <label>
            Erwarteter Volumename (optional)
            <input
              name="opt.expectedVolume"
              defaultValue={d?.options.expectedVolume}
              maxLength={100}
            />
          </label>
        </>
      )}
    </fieldset>
  );
}

const clock = (stamp: number) =>
  new Date(stamp * 1000).toLocaleTimeString("de-DE");
const secs = (x: unknown) =>
  /^\d{1,9}$/.test(String(x)) ? Number(x) : undefined;
const duration = (x?: number) =>
  x === undefined
    ? undefined
    : [Math.floor(x / 3600), Math.floor(x / 60) % 60, x % 60]
        .map((n) => String(n).padStart(2, "0"))
        .join(":");
const shown = (x: unknown) =>
  x != null && !["", "unknown", "null", "undefined"].includes(String(x));
const connected = (d: Device, r?: Device["results"][string]) =>
  d.maintenance
    ? "Wartung"
    : d.stale
      ? "Veraltet"
      : !r
        ? "Ohne Messung"
        : r.communication === "ok"
          ? "Verbunden"
          : r.communication === "error"
            ? "Verbindungsfehler"
            : r.communication === "warning"
              ? "Warnung"
              : "Verbindung offen";

function recorder(d: Device) {
  const sony = d.checks.includes("Sony");
  const key = sony ? "Sony" : d.checks.includes("Demo") ? "Demo" : "ATEM ISO";
  const r = d.results[key];
  const valid =
    !d.maintenance &&
    !d.stale &&
    r?.communication === "ok" &&
    (!sony || r.metrics.connected === "true");
  const m = valid ? r.metrics : {};
  const required = d.assessment.rules.some((rule) => rule.key === "rec");
  const pending = m.recording_pending === "true";
  const active = !pending && m.recording === "true";
  const stopped = !pending && m.recording === "false";
  return { d, r, m, key, required, active, pending, stopped };
}
function Data({ items }: { items: [string, unknown][] }) {
  return (
    <dl>
      {items
        .filter(([, v]) => shown(v))
        .map(([key, v]) => (
          <div key={key}>
            <dt>{key}</dt>
            <dd>{String(v)}</dd>
          </div>
        ))}
    </dl>
  );
}
function Card({ item }: { item: ReturnType<typeof recorder> }) {
  const { d, r, m, key, required, active, pending, stopped } = item;
  const elapsed = active ? secs(m.recording_time_seconds) : undefined;
  const remaining = secs(m.remaining_time_seconds);
  const battery = secs(m.battery);
  const messages = Array.isArray(m.Meldungen) ? m.Meldungen.map(String) : [];
  if (m.temperature_warning === "true")
    messages.push(
      m.overheating === "true" ? "Überhitzung" : "Temperaturwarnung",
    );
  if (shown(m.last_error)) messages.push(String(m.last_error));
  if (required && stopped) messages.push("Aufnahme erforderlich und inaktiv");
  if (shown(r?.metrics.Hinweis)) messages.push(String(r.metrics.Hinweis));
  return (
    <section>
      <div className="rec-caption">
        {key}
        <span>
          {required
            ? "REC erforderlich"
            : d.assessment.rules.some((rule) => rule.key === "stop")
              ? "Stopp erwartet"
              : "Kein REC-Soll"}
        </span>
      </div>
      <h2>{d.name}</h2>
      <div className="rec-state">
        <b
          className={
            active ? "rec-on" : required && stopped ? "error" : "unknown"
          }
        >
          {active ? (
            <>
              <CircleDot />
              REC
            </>
          ) : pending ? (
            "Wartet"
          ) : stopped ? (
            "Inaktiv"
          ) : (
            "Unbekannt"
          )}
        </b>
        {elapsed !== undefined && (
          <strong>
            {key === "Sony" || m.recording_started_at ? "≈ " : ""}
            {duration(elapsed)}
          </strong>
        )}
      </div>
      <Data
        items={[
          ["Verbindung", connected(d, r)],
          [
            "Start (geschätzt)",
            elapsed !== undefined && r?.stamp
              ? clock(Number(m.recording_started_at) || r.stamp - elapsed)
              : undefined,
          ],
          [
            shown(m.remaining_slot)
              ? "Restzeit · Slot " + m.remaining_slot
              : "Restzeit",
            duration(remaining),
          ],
          [
            "Akku",
            battery !== undefined && battery <= 100
              ? battery + " %"
              : undefined,
          ],
          ["Versorgung", m.power_source],
          ["Temperatur", m.temperature_status],
          ["Kartenslot", m.active_card_slot],
          ["Volume", m.volume],
          ["Datenträger", m.disk_status],
          ["Freie Bytes", m.free_bytes],
          [
            "ISO-Modus",
            m.iso_enabled === "true"
              ? "Ein"
              : m.iso_enabled === "false"
                ? "Aus"
                : undefined,
          ],
          [
            key === "Sony" && r?.communication === "ok"
              ? "Kamerawert"
              : "Abruf",
            r?.stamp ? clock(r.stamp) : undefined,
          ],
        ]}
      />
      {messages.length > 0 && (
        <div
          className={r?.operation === "error" || stopped ? "error" : "warning"}
        >
          {messages.join(" · ")}
        </div>
      )}
    </section>
  );
}

function Bus({ d }: { d: Device }) {
  const r = d.results["ATEM ISO"] || d.results.ATEM;
  const m =
    !d.stale && !d.maintenance && r?.communication === "ok" ? r.metrics : {};
  return (
    <section>
      <h2>{d.name}</h2>
      <small>
        {connected(d, r)}
        {r?.stamp ? " · " + clock(r.stamp) : ""}
      </small>
      <Data
        items={[
          ["Modell", m.model],
          ["Videoformat", m.format],
          ["Programm 1", m.program],
          ["Vorschau 1", m.preview],
          ["Programm 2", m.program2],
          ["Vorschau 2", m.preview2],
        ]}
      />
    </section>
  );
}

export default function Recording({ p, ds }: { p: Production; ds: Device[] }) {
  const recorders = ds
    .filter(
      (d) =>
        d.checks.some((c) => ["ATEM ISO", "Sony"].includes(c)) ||
        d.capabilities.includes("rec") ||
        d.name === "Blackmagic ATEM SDI Pro ISO",
    )
    .map(recorder);
  const mixers = ds.filter(
    (d) =>
      d.checks.some((c) => ["ATEM ISO", "ATEM"].includes(c)) ||
      d.name.startsWith("Blackmagic ATEM "),
  );
  const required = recorders.filter((x) => x.required);
  const active = required.filter((x) => x.active).length;
  const phase = p.ops.plan.phases.find((ph) => ph.id === p.ops.active);
  return (
    <div className="rec-page">
      <div className="rec-summary">
        <Clapperboard />
        <div>
          <h2
            className={
              required.length
                ? active === required.length
                  ? "ok"
                  : "warning"
                : ""
            }
          >
            {required.length
              ? active +
                " von " +
                required.length +
                " erforderlichen Recordern nehmen auf"
              : "Aktuell keine Aufnahme vorgeschrieben"}
          </h2>
          <small>
            {phase?.name} · {p.demo ? "Simulation" : "ATEM direkt · Sony via Companion"} · Nur
            bestätigte, aktuelle REC-Werte zählen.
          </small>
        </div>
      </div>
      <div className="rec-grid">
        {recorders.map((item) => (
          <Card key={item.d.id} item={item} />
        ))}
      </div>
      {recorders.length === 0 ? (
        <p>In der Geräteverwaltung Sony oder ATEM ISO zuordnen.</p>
      ) : (
        <small>
          ≈ Geschätzte Sony-Dauer ab beobachtetem Start. ATEM meldet eine
          globale Aufnahme. Einzelne ISO-Dateien bleiben ungeprüft.
        </small>
      )}
      {mixers.length > 0 && (
        <>
          <h2>ATEM · Quellenauswahl</h2>
          <div className="rec-grid">
            {mixers.map((d) => (
              <Bus d={d} key={d.id} />
            ))}
          </div>
          <small>
            Die Auswahl am Mischer bestätigt kein anliegendes Videosignal.
          </small>
        </>
      )}
    </div>
  );
}
