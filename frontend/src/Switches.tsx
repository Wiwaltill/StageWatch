import React, { useEffect, useState } from "react";
import { Grid3X3, Network, Zap } from "lucide-react";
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
  lag?: string;
  vlans?: { id: number; name?: string; tagged?: boolean }[];
  peerName?: string;
  peerPort?: number;
  observedDevice?: number;
  rxErrors?: number;
  txErrors?: number;
  rxDrops?: number;
  txDrops?: number;
};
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
        <select name="opt.portDiscovery" defaultValue={o.portDiscovery || "1"}>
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
function PortNetworks({ port }: { port: Port }) {
  if (!port.lag && !port.vlans?.length) return null;
  return (
    <div className="portNetworks">
      {port.lag && <small className="lagBadge">{port.lag}</small>}
      {port.vlans?.map((v) => {
        const name = v.name === "default" ? "Default" : v.name;
        const tag = v.tagged == null ? "" : v.tagged ? "T" : "U";
        return (
          <small
            key={v.id}
            data-vlan={v.id}
            data-tagged={v.tagged}
            title={[v.id, name, tag].filter(Boolean).join(" · ")}
          >
            {v.id}
            {name && <span className="vlanName"> · {name}</span>}
            {tag && <span> · {tag}</span>}
          </small>
        );
      })}
    </div>
  );
}

function ports(d: D) {
  return (
    (rackData(d).ports as Port[] | undefined) ??
    Array.from({ length: 12 }, (_, i): Port => ({ number: i + 1 }))
  );
}
function devicesAtPort(ds: D[], switchId: number, port: Port) {
  return ds.filter(
    (d) => d.switch === switchId && Number(d.switch_port) === port.number &&
      (d.options.autoPort !== "1" ||
        (port.link === 1 && d.portObserved && d.id === port.observedDevice)),
  );
}

function lastPortName(sw: D, port: Port) {
  return port.link === 2 || port.link === 7 ? sw.lastPorts?.[port.number] : undefined;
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
    if (!port) return "";
    const names = devicesAtPort(ds, d.id, port).map(
      (x) => x.name + (x.portObserved ? "" : " (hinterlegt)"),
    );
    if (port.peer) names.push(port.peer);
    const last = lastPortName(d, port);
    if (!names.length && last) names.push(last + " (zuletzt)");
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
        <PortNetworks port={focus} />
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

type CableLink = {
  left: number;
  right: number;
  from: number;
  to: number;
  label: string;
};

function Trunks({ links, count }: { links: CableLink[]; count: number }) {
  // Give every end its own socket. Outer cables run above inner ones.
  const sockets = Array.from({ length: count }, (_, index) => [
    ...links.filter((c) => c.right === index),
    ...links.filter((c) => c.left === index).reverse(),
  ]);
  const x = (index: number, link: CableLink) => {
    const row = sockets[index];
    return (
      (100 * (index + (row.indexOf(link) + 1) / (row.length + 1))) / count + "%"
    );
  };
  return (
    <div className="trunks" style={{ height: 32 + links.length * 20 }}>
      {links.map((link, n) => (
        <div
          className="cableLine"
          role="img"
          aria-label={link.label}
          title={link.label}
          key={link.left + "-" + link.from}
          style={{
            left: x(link.left, link),
            right: "calc(100% - " + x(link.right, link) + ")",
            bottom: 0,
            height: 32 + n * 20,
          }}
        >
          <span>P{link.from}</span>
          <span>P{link.to}</span>
        </div>
      ))}
    </div>
  );
}

// Companion reconciliation maintains these dependencies, including USB moves.
function decksByDock(ds: D[]) {
  const surfaces = ds.filter(
    (d) =>
      d.checks.includes("Oberfläche") && d.instance?.startsWith("streamdeck:"),
  );
  const docks = new Set(
    surfaces
      .filter((d) => d.kind === "Netzwerkgerät" || /network dock/i.test(d.name))
      .map((d) => d.id),
  );
  const result = new Map<number, D[]>();
  for (const deck of surfaces) {
    if (docks.has(deck.id) || deck.switch) continue;
    const parents = deck.dependencies.filter((id) => docks.has(id));
    if (parents.length !== 1) continue;
    const [dock] = parents;
    result.set(dock, [...(result.get(dock) || []), deck]);
  }
  return result;
}

function DeckBranch({ decks }: { decks?: D[] }) {
  if (!decks?.length) return null;
  return (
    <ul className="dockDecks" aria-label="Stream Decks am Network Dock">
      {decks.map((deck) => {
        const connected =
          deck.stale || deck.maintenance
            ? undefined
            : deck.results["Oberfläche"]?.metrics.isConnected;
        const state = deck.maintenance
          ? "maintenance"
          : connected === true
            ? "ok"
            : connected === false
              ? "error"
              : "unknown";
        return (
          <li key={deck.id}>
            <div className="deckNode">
              <Grid3X3 size={16} aria-hidden="true" />
              <span>{deck.name}</span>
              <small className={state}>
                {deck.maintenance
                  ? "Wartung"
                  : connected === true
                    ? "Verbunden"
                    : connected === false
                      ? "Offline"
                      : "Unbekannt"}
              </small>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function Topology({ ds, switches }: { ds: D[]; switches: D[] }) {
  const decks = decksByDock(ds);
  const assigned = new Set<number>();
  const byId = new Map(ds.map((d) => [d.id, d]));
  const names = new Map<string, D[]>();
  for (const sw of switches) {
    const name = String(rackData(sw).name || "");
    if (name) names.set(name, [...(names.get(name) || []), sw]);
  }
  const joins: CableLink[] = [];
  const cards = switches.map((sw, index) => {
    const data = rackData(sw);
    const all = ports(sw)
      .slice()
      .sort((a, b) => a.number - b.number);
    const local = String(data.name || "");
    const rows = all.map((port) => {
      const remote = names.get(port.peerName || "");
      const other = remote?.length === 1 ? remote[0] : undefined;
      const back =
        other &&
        other.id !== sw.id &&
        names.get(local)?.length === 1 &&
        ports(other).some(
          (q) =>
            q.link === 1 &&
            q.number === port.peerPort &&
            q.peerName === local &&
            q.peerPort === port.number,
        );
      if (
        back &&
        other &&
        port.link === 1 &&
        port.peerPort &&
        index < switches.indexOf(other)
      ) {
        joins.push({
          left: index,
          right: switches.indexOf(other),
          from: port.number,
          to: port.peerPort,
          label:
            local +
            " · P" +
            port.number +
            " ↔ " +
            port.peerName +
            " · P" +
            port.peerPort,
        });
      }
      const children = devicesAtPort(ds, sw.id, port);
      const idle = !children.length && (port.link === 2 || port.link === 7);
      const live = port.link === 1;
      const last = lastPortName(sw, port);
      const entries = children.map((d) => {
        assigned.add(d.id);
        const confirmed =
          live && d.portObserved && port.observedDevice === d.id;
        return (
          <span key={d.id}>
            {d.name}
            {!confirmed && (
              <small>
                {" "}
                · hinterlegt
              </small>
            )}
          </span>
        );
      });
      return (
        <li
          key={port.number}
          data-idle={idle || undefined}
          data-link={
            live
              ? "up"
              : port.link === 2 || port.link === 7
                ? "down"
                : "unknown"
          }
        >
          <div className="leaf">
            <b
              className={
                live
                  ? "ok"
                  : [2, 7].includes(port.link || 0)
                    ? "error"
                    : "unknown"
              }
            >
              P{port.number}
            </b>
            <div className="endpoint">
              {entries}
              {port.peer && <span>{port.peer}</span>}
              {!entries.length && !port.peer && (
                last ? <span>{last} <small>· zuletzt</small></span> :
                  (port.alias || live || !port.vlans?.length) &&
                  <small>{port.alias || (live ? "Gerät nicht erkannt" : "–")}</small>
              )}
              {back && live && port.lag ? (
                <div className="portNetworks">
                  <small className="lagBadge">Auto LAG</small>
                </div>
              ) : (
                <PortNetworks port={port} />
              )}
            </div>
            <small>
              {!live ? (
                summary(port)
              ) : port.poeWatts ? (
                <>
                  <Zap size={13} aria-label="PoE" />
                  {watts(port)}
                </>
              ) : (
                "Link"
              )}
            </small>
          </div>
          {children.map((child) => (
            <DeckBranch key={child.id} decks={decks.get(child.id)} />
          ))}
        </li>
      );
    });
    return (
      <article key={sw.id}>
        <div className="switchNode">
          <Network size={22} aria-hidden="true" />
          <div>
            <strong>{local || sw.name}</strong>
            <small>
              {local && local !== sw.name ? sw.name + " · " : ""}
              {sw.host || "Keine IP"}
            </small>
          </div>
        </div>
        {rows.some(Boolean) ? (
          <ul>{rows}</ul>
        ) : (
          <p>
            {data.ports
              ? "Keine weiteren aktiven Ports"
              : "Keine aktuellen Portdaten"}
          </p>
        )}
        {sw.options.portDiscovery === "0" && (
          <small>Automatische Portzuordnung deaktiviert</small>
        )}
      </article>
    );
  });
  const open = ds.filter(
    (d) =>
      !assigned.has(d.id) &&
      !switches.includes(d) &&
      (d.host || d.options.discoveryMac || d.switch) &&
      ["Netzwerkgerät", "Rechner"].includes(d.kind),
  );
  const dependencies = ds.filter((d) =>
    d.dependencies.some((id) => byId.has(id)),
  );
  return (
    <section className="rack topology">
      <h2>Netzwerktopologie</h2>
      {cards.length ? (
        <div
          className="treeViewport"
          tabIndex={0}
          role="region"
          aria-label="Netzwerkbaum"
        >
          <div
            className="networkTree"
            style={{
              minWidth:
                switches.length === 1
                  ? "100%"
                  : switches.length *
                    Math.max(
                      376,
                      ...switches.map(
                        (_, i) =>
                          48 *
                          (1 +
                            joins.filter((c) => c.left === i || c.right === i)
                              .length),
                      ),
                    ),
            }}
          >
            {joins.length > 0 && (
              <Trunks links={joins} count={switches.length} />
            )}
            <div className="branches">{cards}</div>
          </div>
        </div>
      ) : (
        <p>Warte auf Switch-Daten. Die Ansicht entsteht automatisch.</p>
      )}
      {!!open.length && (
        <details>
          <summary>Ohne eindeutigen Port · {open.length}</summary>
          {open.map((d) => (
            <div key={d.id}>
              {d.name} {d.host && " · " + d.host}
              <DeckBranch decks={decks.get(d.id)} />
            </div>
          ))}
        </details>
      )}
      {!!dependencies.length && (
        <details>
          <summary>Logische Abhängigkeiten · {dependencies.length}</summary>
          {dependencies.map((d) => (
            <div key={d.id}>
              {d.name} ←{" "}
              {d.dependencies
                .map((id) => byId.get(id)?.name)
                .filter(Boolean)
                .join(", ")}
            </div>
          ))}
        </details>
      )}
    </section>
  );
}
export default function Switches({ p, ds }: Props) {
  const switches = ds.filter(
    (x) => x.checks.includes("M4250") || x.name.includes("M4250"),
  );
  return (
    <>
      <Topology key={p.id} switches={switches} ds={ds} />
      <div className="switchGrid">
        {switches.map((x) => (
          <Rack key={x.id} d={x} ds={ds} />
        ))}
      </div>
    </>
  );
}
