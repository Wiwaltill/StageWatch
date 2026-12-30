import React from "react";
import type { Device, Production, EventRow } from "./main";
import "./audio.css";

const shure = "Shure QLXD4",
  midas = "Midas M32R";
const pad = (n: number) => String(n).padStart(2, "0");
const moment = (t?: number) =>
  t ? new Date(t * 1000).toLocaleTimeString("de-DE") : "—";
const slot = (d: Device) =>
  Number(d.options?.radio_slot || d.name.match(/^Shure QLXD4 ([1-6])$/)?.[1]) ||
  null;

export function Fields({
  d,
  checks = d?.checks || [],
}: {
  d?: Device;
  checks?: string[];
}) {
  const port = (name: string, kind: string, number: number) => (
    <label>
      {kind}-Port
      <input
        name={"opt." + name}
        type="number"
        min={1}
        max={65535}
        defaultValue={d?.options?.[name] || ""}
        placeholder={String(number)}
      />
    </label>
  );
  return (
    <>
      {checks.includes(shure) && (
        <fieldset>
          <legend>Shure QLXD4</legend>
          <div className="pair">
            <label>
              Funkkanal in StageWatch
              <input
                type="number"
                min={1}
                max={99}
                name="opt.radio_slot"
                defaultValue={d ? slot(d) || "" : ""}
                placeholder="1–6"
              />
            </label>
            {port("shure_port", "TCP", 2202)}
          </div>
          <p>
            Pro Empfänger eine eigene Geräteadresse hinterlegen. Reservekanäle
            in den Erwartungen je Phase auf „Optional“ setzen.
          </p>
        </fieldset>
      )}
      {checks.includes(midas) && (
        <fieldset>
          <legend>Midas M32R Live</legend>
          {port("midas_port", "UDP", 10023)}
          <div className="pair">
            <label>
              Eingänge (1–32)
              <input
                name="opt.midas_channels"
                defaultValue={d?.options?.midas_channels || ""}
                placeholder="1, 2, 17"
                pattern=" *([1-9]|0[1-9]|[12][0-9]|3[012]) *(, *([1-9]|0[1-9]|[12][0-9]|3[012]) *){0,7}"
              />
            </label>
            <label>
              Busse (1–16)
              <input
                name="opt.midas_buses"
                defaultValue={d?.options?.midas_buses || ""}
                placeholder="3, 4"
                pattern=" *([1-9]|0[1-9]|1[0-6]) *(, *([1-9]|0[1-9]|1[0-6]) *){0,7}"
              />
            </label>
          </div>
          <p>
            Jeweils höchstens acht Nummern mit Komma trennen. Nur die gewählten
            Namens- und Mute-Werte werden zusätzlich abgerufen.
          </p>
        </fieldset>
      )}
    </>
  );
}

function Battery({ m }: { m: Record<string, unknown> }) {
  const bars = typeof m.battery_bars === "number" ? m.battery_bars : null;
  const type: Record<string, string> = {
    ALKA: "Alkali",
    LION: "Li-Ion",
    LITH: "Lithium",
    NIMH: "NiMH",
  };
  return (
    <div className="radioCell">
      <span>Batterie · {type[String(m.chemistry)] || "Typ unbekannt"}</span>
      <div>
        <div aria-hidden className="radioMeter">
          {[1, 2, 3, 4, 5].map((i) => (
            <i
              key={i}
              className={bars !== null && i <= bars ? "radioLit" : ""}
            />
          ))}
        </div>
        {bars === null ? "—" : bars + "/5"}
        {typeof m.battery_percent === "number" && <b>{m.battery_percent} %</b>}
        {typeof m.battery_minutes === "number" && (
          <b>{m.battery_minutes} min</b>
        )}
      </div>
    </div>
  );
}

function state(d: Device, name: string) {
  const result = d.results[name];
  if (d.maintenance) return "Wartung";
  if (d.stale) return "Veraltet";
  if (!d.checks.includes(name) || !d.host) return "Nicht konfiguriert";
  if (result?.communication === "ok") return "Antwort empfangen";
  return String(result?.metrics.Hinweis || "Unbekannt");
}

function Value({ label, value }: { label: string; value: unknown }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{String(value ?? "—") || "—"}</dd>
    </div>
  );
}

function RadioCard({
  d,
  events,
  duplicate,
}: {
  d: Device;
  events: EventRow[];
  duplicate: boolean;
}) {
  const result = d.results[shure];
  const m = !d.stale && !d.maintenance ? result?.metrics || {} : {};
  const tx =
    m.transmitter && m.transmitter !== "UNKN"
      ? String(m.transmitter)
      : "Nicht bestätigt";
  const incident = events.find((e) => e.device === d.id && !e.end);
  const issue = [
    "Nicht erfüllt",
    "Nicht überprüfbar",
    "Veraltet",
    "Folgefehler",
  ].includes(d.assessment.state);
  const code = slot(d);
  return (
    <article>
      <div className="radioTitle">
        <span>{code ? "FUNK " + pad(code) : "FUNK"}</span>
        <small>{moment(result?.stamp)}</small>
      </div>
      <h3>{d.name}</h3>
      {duplicate && <span className="warning">Kanalnummer doppelt belegt</span>}
      <dl>
        <Value label="Empfänger" value={state(d, shure)} />
        <Value label="Geräte-ID" value={m.receiver} />
        <Value label="Kanalname" value={m.channel} />
        <Value label="Sender" value={tx} />
        <Value
          label="Frequenz"
          value={
            m.frequency ? String(m.frequency).replace(".", ",") + " MHz" : "—"
          }
        />
      </dl>
      <Battery m={m} />
      <dl>
        <Value
          label="RF / Audio · roh"
          value={
            String(m.rf ?? "—") +
            " / " +
            String(m.audio ?? "—") +
            (m.antenna ? " · " + String(m.antenna) : "")
          }
        />
        <Value
          label="Sender-Mute"
          value={m.mute === "ON" ? "Aktiv" : m.mute === "OFF" ? "Aus" : "—"}
        />
      </dl>
      {!!m.Warnung && <b className="warning">{String(m.Warnung)}</b>}
      <div className="radioState">
        <span className={issue ? "warning" : "unknown"}>
          {d.assessment.state}
        </span>
        {incident ? (
          <span className={incident.level}>
            {incident.ack ? "Quittiert" : "Alarm offen"} · {incident.reason}
          </span>
        ) : (
          <small>Kein offener Alarm</small>
        )}
      </div>
    </article>
  );
}

type Strip = { id: string; name: string; mute: boolean | null };

function MixerCard({ d }: { d: Device }) {
  const result = d.results[midas],
    m = !d.stale && !d.maintenance ? result?.metrics || {} : {};
  const strips = (m.strips || []) as Strip[];
  return (
    <article>
      <div className="radioTitle">
        <span>MIDAS · OSC</span>
        <small>{moment(result?.stamp)}</small>
      </div>
      <h3>{d.name}</h3>
      <dl>
        <Value label="Status" value={state(d, midas)} />
        <Value label="Modell" value={m.model} />
        <Value label="Firmware" value={m.firmware} />
        <Value label="Pultname" value={m.mixer} />
        <Value label="Show" value={m.show} />
        <Value label="Markierter Slot" value={m.slot} />
        <Value label="Clock-Quelle" value={m.clock} />
        <Value label="Abtastrate" value={m.rate} />
      </dl>
      {strips.length > 0 && (
        <div className="audioStrips">
          {strips.map((x) => (
            <div key={x.id}>
              <small>
                {x.id.startsWith("/ch/") ? "Kanal" : "Bus"} {x.id.slice(-2)}
              </small>
              <b>{x.name || "—"}</b>
              <span>
                {x.mute === null
                  ? "Unbekannt"
                  : x.mute
                    ? "Mute aktiv"
                    : "Mute aus"}
              </span>
            </div>
          ))}
        </div>
      )}
    </article>
  );
}

export default function AudioPage({
  p,
  ds,
  events = [],
}: {
  p: Production;
  ds: Device[];
  events?: EventRow[];
}) {
  const receivers = ds
    .filter(
      (d) => d.checks.includes(shure) || /^Shure QLXD4 [1-6]$/.test(d.name),
    )
    .sort((a, b) => (slot(a) || 100) - (slot(b) || 100) || a.id - b.id);
  const iem = "Sennheiser SR IEM G4";
  const senders = ds.filter((d) => d.checks.includes(iem));
  const mixers = ds.filter(
    (d) => d.checks.includes(midas) || d.name === "Midas M32R Live",
  );
  const phase = p.ops.plan.phases.find((x) => x.id === p.ops.active);
  return (
    <section className="radioPage">
      {ds.map((d) => {
        const metrics = d.results["Mac-Prozess"]?.metrics;
        if (!d.checks.includes("Mac-Prozess") || (!metrics?.Messung &&
            d.name.toLowerCase() !== "schallpegel schorsch")) return null;
        const live = !d.stale && !d.maintenance && metrics;
        return (
          <section className="schorsch" key={d.id}>
            <h2>{d.name}</h2>
            <span>{d.maintenance ? "Wartung" : live ? "App " + String(live.Prozess) : "Keine aktuellen Daten"}</span>
            {live && <>
              <b className={live.messprotokoll === true ? "ok" : live.messprotokoll === false ? "warning" : ""}>
                {String(live.Messung)}
              </b>
              {typeof live.letzterMesspunkt === "number" &&
                <small>Letzter Messpunkt · {new Date(live.letzterMesspunkt * 1000).toLocaleString("de-DE")}</small>}
            </>}
          </section>
        );
      })}
      <h2>Funkübersicht</h2>
      <p>
        {phase?.name} ·{" "}
        {receivers.filter((d) => d.host && d.checks.includes(shure)).length}{" "}
        Empfänger konfiguriert. Für Reservekanäle je Phase „Optional“ wählen.
      </p>
      <div className="radioGrid">
        {receivers.map((d) => (
          <RadioCard
            key={d.id}
            d={d}
            events={events}
            duplicate={
              !!slot(d) &&
              receivers.some((x) => x.id !== d.id && slot(x) === slot(d))
            }
          />
        ))}
        {Array.from({ length: Math.max(0, 6 - receivers.length) }, (_, i) => (
          <article className="radioVacant" key={"free" + i}>
            <b>Freier Platz</b>
            <span>Shure QLXD4 unter Geräte zuweisen</span>
          </article>
        ))}
      </div>
      <p>
        „Nicht bestätigt“ kann auch einen ausgeschalteten Sender bedeuten.
        Balken entsprechen der Senderanzeige. RF- und Audio-Rohwerte erscheinen
        nur bei bereits eingehenden Pegeldaten.
      </p>
      {senders.length > 0 && (
        <>
          <h2>In-Ear-Monitoring</h2>
          <div className="radioGrid">
            {senders.map((d) => {
              const r = d.results[iem];
              const m =
                p.mode === "active" &&
                !d.stale &&
                !d.maintenance &&
                r?.communication === "ok"
                  ? r.metrics
                  : null;
              return (
                <article key={d.id}>
                  <div className="radioTitle">
                    <h3>{d.name}</h3>
                    {m && typeof m.rfMuted === "boolean" && (
                      <b className={m.rfMuted ? "warning" : "ok"}>
                        {m.rfMuted ? "HF stumm" : "HF freigegeben"}
                      </b>
                    )}
                  </div>
                  {m ? (
                    <dl>
                      <div>
                        <dt>Frequenz</dt>
                        <dd>
                          {typeof m.frequencyMHz === "number" ? m.frequencyMHz.toFixed(3).replace(".", ",") + " MHz" : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt>Bank / Kanal</dt>
                        <dd>
                          {String(m.bank ?? "—")} / {String(m.channel ?? "—")}
                        </dd>
                      </div>
                      <div>
                        <dt>Modus</dt>
                        <dd>{String(m.mode ?? "—")}</dd>
                      </div>
                      <div>
                        <dt>Firmware</dt>
                        <dd>{String(m.firmware ?? "—")}</dd>
                      </div>
                    </dl>
                  ) : (
                    <small>
                      {d.maintenance
                        ? "Wartung"
                        : "Keine aktuelle Sendermeldung"}
                    </small>
                  )}
                </article>
              );
            })}
          </div>
        </>
      )}
      <h2>Mischpult</h2>
      {mixers.length ? (
        <div className="radioGrid">
          {mixers.map((d) => (
            <MixerCard d={d} key={d.id} />
          ))}
        </div>
      ) : (
        <p>Am Mischpult unter „Geräte“ die Prüfung Midas M32R auswählen.</p>
      )}
      <p>
        Die Markierung im Show-Menü kann von der geladenen Szene abweichen. Die
        gewählte Clock-Quelle bestätigt keine Synchronisierung. Mute bezieht
        sich auf den jeweiligen Mix-Schalter.
      </p>
    </section>
  );
}
