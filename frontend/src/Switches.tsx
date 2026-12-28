import React, { useEffect, useRef, useState } from "react";
import type { Device, Production } from "./main";
import "./switches.css";
type D = Device & { options?: Record<string, string> };
type Port = {
  number: number;
  ifIndex?: number;
  indexName?: string;
  alias?: string;
  admin?: number;
  link?: number;
  speed?: number;
  rx?: number;
  tx?: number;
  rxPct?: number;
  txPct?: number;
  duplex?: number;
  changed?: number;
  poe?: number;
  poeWatts?: number;
  peer?: string;
  observedDevice?: number;
  rxErrors?: number;
  txErrors?: number;
  rxDrops?: number;
  txDrops?: number;
};
type Position = Record<string, number[]>;
type Props = { p: Production; ds: D[] };
export function Fields({
  d,
  checks = d?.checks,
}: {
  d?: D;
  checks?: string[];
}) {
  if (!checks?.includes("M4250")) return null;
  const o = d?.options || {};
  return (
    <fieldset>
      <legend>M4250 · SNMP überwachen</legend>
      <label>
        Lesender Zugang
        <select name="opt.snmpVersion" defaultValue={o.snmpVersion || "3"}>
          <option value="3">SNMPv3 · lokales Profil</option>
          <option value="2c">SNMPv2c · isoliertes Netz</option>
        </select>
      </label>
      <small>
        SNMPv3 mit SHA512 oder SHA ohne Verschlüsselung unter Integrationen
        einrichten. Für authPriv das lokale Net-SNMP-Profil verwenden.
      </small>
      <label>
        12 ifIndex-Werte in Portreihenfolge, durch Komma getrennt (für
        automatische Erkennung mit SHA-Leseprofil leer lassen)
        <input name="opt.ifIndices" defaultValue={o.ifIndices} />
      </label>
      <label>
        Pflichtports 1 bis 12, durch Komma getrennt
        <input name="opt.linkRequired" defaultValue={o.linkRequired} />
      </label>
      <label>
        Intervall (Sekunden)
        <input
          type="number"
          min={5}
          max={25}
          name="opt.snmpInterval"
          defaultValue={o.snmpInterval || 10}
        />
      </label>
      <label>
        Portzuordnung · SHA512
        <select name="opt.portDiscovery" defaultValue={o.portDiscovery || "0"}>
          <option value="0">Manuell</option>
          <option value="1">Automatisch über MAC-Tabelle und LLDP</option>
        </select>
      </label>
      <label>
        Power-Ethernet-MIB
        <select name="opt.snmpPoe" defaultValue={o.snmpPoe || "0"}>
          <option value="0">Aus</option>
          <option value="1">PSE-Gruppe 1 · bestätigte Zuordnung</option>
        </select>
      </label>
    </fieldset>
  );
}
const watts = (port: Port) =>
  port.poeWatts == null
    ? "–"
    : port.poeWatts.toLocaleString("de-DE", { maximumFractionDigits: 3 }) +
      " W";
const display = (n?: number, unit = "") => (n == null ? "–" : n + unit);
const summary = (port: Port) =>
  port.link === 1
    ? "Link"
    : port.link === 2
      ? "Getrennt"
      : port.link === 6
        ? "Nicht bestückt"
        : port.link === 7
          ? "Unterbrochen"
          : "Unbekannt";
function rackData(d: D) {
  return d.stale || d.maintenance ? {} : d.results.M4250?.metrics || {};
}
function ports(d: D) {
  return (
    (rackData(d).ports as Port[] | undefined) ??
    Array.from({ length: 12 }, (_, i): Port => ({ number: i + 1 }))
  );
}
function Rack({ d, ds }: { d: D; ds: D[] }) {
  const data = rackData(d),
    all = ports(d);
  const [selected, pick] = useState(1),
    [query, filter] = useState(""),
    [sort, order] = useState<"number" | "rx" | "tx">("number");
  const [history, save] = useState<{ stamp: number; ports: Port[] }[]>([]);
  const stamp = d.results.M4250?.stamp;
  useEffect(() => {
    if (stamp && data.ports)
      save((prev) => [...prev.slice(-29), { stamp, ports: all }]);
  }, [stamp]);
  const assignments = (n: number) => {
    const port = all.find((p) => p.number === n);
    const names = ds
      .filter((x) => x.switch === d.id && x.switch_port.trim() === String(n))
      .map(
        (x) =>
          x.name +
          (x.portObserved
            ? ""
            : x.options.autoPort === "1"
              ? " (zuletzt)"
              : ""),
      );
    if (port?.peer) names.push(port.peer);
    return names.join(", ");
  };
  const loss = (data.linkLoss || []) as number[];
  const focus = all[selected - 1];
  const rows = all
    .filter((x) =>
      [x.number, x.indexName, x.alias, summary(x), assignments(x.number)]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "number"
        ? a.number - b.number
        : (b[sort] ?? -1) - (a[sort] ?? -1),
    );
  return (
    <section className="rack">
      <h2>{d.name}</h2>
      <small>
        {d.stale
          ? "Messung veraltet"
          : String(
              data.Hinweis || data.description || "SNMP nicht bestätigt",
            )}{" "}
        · {stamp ? new Date(stamp * 1000).toLocaleTimeString("de-DE") : "–"}
      </small>
      <p>
        {String(data.name || d.host || "Keine Adresse")} · Betriebszeit{" "}
        {display(
          data.uptime == null
            ? undefined
            : Math.floor(Number(data.uptime) / 6000),
          " min",
        )}{" "}
        · PoE {display(data.poeUse as number, " W")} /{" "}
        {display(data.poeBudget as number, " W")} · Frei{" "}
        {display(data.poeFree as number, " W")}
      </p>
      {typeof data.portNote === "string" && <small>{data.portNote}</small>}
      <div className="jackStrip">
        {all.map((x) => (
          <button
            key={x.number}
            aria-pressed={x.number === selected}
            className={
              loss.includes(x.number)
                ? "error"
                : x.link === 1
                  ? "ok"
                  : x.link && x.link !== 2 && x.link !== 6
                    ? "warning"
                    : "unknown"
            }
            onClick={() => pick(x.number)}
          >
            <b>
              {x.number}
              {x.poe === 3 && <span className="maintenance"> ⚡</span>}
            </b>
            {x.number > 10 ? "SFP" : "RJ45"}
            <small>{summary(x)}</small>
            {x.poeWatts != null && <small>{watts(x)}</small>}
          </button>
        ))}
      </div>
      <details open>
        <summary>
          Port {selected} · {focus.indexName || "–"} ·{" "}
          {assignments(selected) || "Keine Zuordnung"}
        </summary>
        <p>
          {focus.alias} · ifIndex {display(focus.ifIndex)} · Administration{" "}
          {focus.admin === 1 ? "aktiv" : focus.admin === 2 ? "aus" : "–"} ·{" "}
          {display(focus.speed, " Mbit/s")} ·{" "}
          {focus.duplex === 3
            ? "Vollduplex"
            : focus.duplex === 2
              ? "Halbduplex"
              : "Duplex unbekannt"}{" "}
          · Letzter Wechsel nach{" "}
          {display(
            focus.changed == null ? undefined : focus.changed / 100,
            " s",
          )}{" "}
          Laufzeit · PoE{" "}
          {["–", "deaktiviert", "sucht", "liefert", "Fehler", "Test", "Fehler"][
            focus.poe || 0
          ] || "–"}{" "}
          {watts(focus)}
        </p>
        <p>
          Fehler RX / TX {display(focus.rxErrors)} / {display(focus.txErrors)} ·
          Verworfen {display(focus.rxDrops)} / {display(focus.txDrops)}
        </p>
        <div className="portHistory">
          {history.map((h) => {
            const x = h.ports[selected - 1];
            return (
              <div
                key={h.stamp}
                title={
                  new Date(h.stamp * 1000).toLocaleTimeString() +
                  " · RX " +
                  display(x.rxPct, "%") +
                  " · TX " +
                  display(x.txPct, "%")
                }
              >
                <span style={{ height: (x.rxPct || 0) + "%" }} />
                <span style={{ height: (x.txPct || 0) + "%" }} />
              </div>
            );
          })}
        </div>
        <small>Auslastung RX / TX seit Öffnen · maximal 30 Messungen</small>
      </details>
      <div className="views">
        <input
          placeholder="Port, Status oder Gerät"
          value={query}
          onChange={(e) => filter(e.target.value)}
        />
        <select
          aria-label="Ports sortieren"
          value={sort}
          onChange={(e) => order(e.target.value as typeof sort)}
        >
          <option value="number">Portnummer</option>
          <option value="rx">RX absteigend</option>
          <option value="tx">TX absteigend</option>
        </select>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Port",
                "Status",
                "Gerät",
                "PoE",
                "RX Mbit/s",
                "TX Mbit/s",
                "RX %",
                "TX %",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((x) => (
              <tr key={x.number} onClick={() => pick(x.number)}>
                <td>
                  {x.number} · {x.indexName || "–"}
                </td>
                <td>{summary(x)}</td>
                <td>{assignments(x.number) || "–"}</td>
                <td>{watts(x)}</td>
                {[x.rx, x.tx, x.rxPct, x.txPct].map((v, i) => (
                  <td key={i}>{display(v)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function MapView({ p, ds }: Props) {
  const layout = (p.settings as { layout?: Position }).layout;
  const [positions, locate] = useState<Position>(layout || {}),
    [scale, zoom] = useState(1),
    [msg, notify] = useState("");
  const drag = useRef<{ id: number; x: number; y: number } | undefined>(
    undefined,
  );
  const groups = p.settings.networks;
  function arrange(key: "segment" | "location" | "trade") {
    const cols = Array.from(new Set(ds.map((d) => d[key]))),
      rows: Record<string, number> = {};
    return Object.fromEntries(
      ds.map((x) => [
        x.id,
        [
          20 + cols.indexOf(x[key]) * 245,
          25 + ((rows[x[key]] = (rows[x[key]] || 0) + 1) - 1) * 102,
        ],
      ]),
    );
  }
  const xy = { ...arrange("segment"), ...positions };
  const width = Math.max(960, ...Object.values(xy).map(([x]) => x + 280)),
    height = Math.max(560, ...Object.values(xy).map(([, y]) => y + 130));
  const edges = ds.flatMap((d) =>
    Array.from(new Set([d.switch, ...d.dependencies])).flatMap((parent) => {
      const other = ds.find((x) => x.id === parent);
      if (!other) return [];
      const port =
        parent === d.switch
          ? ports(other).find((x) => x.number === Number(d.switch_port))
          : undefined;
      const [x, y] = xy[d.id],
        [a, b] = xy[other.id];
      const failure =
        other.status === "error" || [2, 7].includes(port?.link || 0);
      return (
        <g key={d.id + "-" + parent}>
          <line
            x1={x + 100}
            y1={y + 34}
            x2={a + 100}
            y2={b + 34}
            stroke={
              failure ? "#ff6365" : port?.link === 1 ? "#46c9a8" : "#697889"
            }
            strokeWidth={failure ? 4 : 2}
            strokeDasharray={parent === d.switch ? "" : "6 6"}
          />
        </g>
      );
    }),
  );
  return (
    <section className="rack">
      <h2>Netzwerktopologie</h2>
      <p>
        Knoten ziehen · Hintergrund verschieben · Durchgezogen für
        Switch-Verbindung, gestrichelt für Abhängigkeit
      </p>
      <div className="views">
        <button onClick={() => zoom(Math.max(0.35, scale - 0.15))}>−</button>
        <button onClick={() => zoom(Math.min(2, scale + 0.15))}>+</button>
        {(["segment", "location", "trade"] as const).map((key, i) => (
          <button key={key} onClick={() => locate(arrange(key))}>
            {["Netz / VLAN", "Standort", "Gewerk"][i]}
          </button>
        ))}
        <button
          className="primary"
          onClick={async () => {
            try {
              const r = await fetch("/api/layout/" + p.id, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(xy),
              });
              notify(r.ok ? "Anordnung gespeichert" : "Speichern abgewiesen");
            } catch {
              notify("Server nicht erreichbar");
            }
          }}
        >
          Speichern
        </button>
        {msg}
      </div>
      <div
        className="netmap"
        onPointerDown={(e) => {
          const id = Number(
            (e.target as Element)
              .closest("[data-node]")
              ?.getAttribute("data-node"),
          );
          const [x, y] = xy[id] || [
            -e.currentTarget.scrollLeft,
            -e.currentTarget.scrollTop,
          ];
          drag.current = {
            id,
            x: e.clientX - x * (id ? scale : 1),
            y: e.clientY - y * (id ? scale : 1),
          };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onLostPointerCapture={() => (drag.current = undefined)}
        onPointerMove={(e) => {
          if (!drag.current) return;
          const { x, y, id } = drag.current;
          if (!id) {
            e.currentTarget.scrollLeft = x - e.clientX;
            e.currentTarget.scrollTop = y - e.clientY;
          } else
            locate((prev) => ({
              ...prev,
              [id]: [
                Math.max(0, Math.round((e.clientX - x) / scale)),
                Math.max(0, Math.round((e.clientY - y) / scale)),
              ],
            }));
        }}
      >
        <div
          style={{
            width: width * scale,
            height: height * scale,
            overflow: "hidden",
          }}
        >
          <div
            style={{
              position: "relative",
              transformOrigin: "top left",
              transform: "scale(" + scale + ")",
              width,
              height,
            }}
          >
            <svg width={width} height={height} style={{ width, height }}>
              {edges}
            </svg>
            {ds.map((x) => {
              const [left, top] = xy[x.id],
                sw = ds.find((y) => y.id === x.switch),
                link =
                  sw &&
                  ports(sw).find((y) => y.number === Number(x.switch_port)),
                net = groups.find((n) => n.name === x.segment);
              return (
                <div
                  key={x.id}
                  data-node={x.id}
                  className={"netnode " + x.status}
                  style={{ left, top }}
                >
                  {x.name}
                  <small>
                    {x.location} · {x.segment || "Ohne Netz"}{" "}
                    {net?.vlan ? " · VLAN " + net.vlan : ""}
                  </small>
                  {sw && (
                    <small>
                      ↑ {sw.name} · {x.switch_port}{" "}
                      {link
                        ? summary(link) +
                          " · " +
                          display(link.rxPct, "%") +
                          " / " +
                          display(link.txPct, "%")
                        : ""}
                    </small>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
export default function Switches({ p, ds }: Props) {
  const switches = ds.filter(
    (x) => x.checks.includes("M4250") || x.name.includes("M4250"),
  );
  return (
    <>
      <MapView key={p.id} p={p} ds={ds} />
      <div className="switchGrid">
        {switches.map((x) => (
          <Rack key={x.id} d={x} ds={ds} />
        ))}
      </div>
    </>
  );
}
