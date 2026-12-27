import React, { useEffect, useState } from "react";
type Health = {
  ok: boolean;
  uptime: number;
  cpu: number;
  memory: number;
  clients: number;
  loop: number;
  alarms: number;
  bytes: number;
  database: boolean;
  failed: Record<string, number>;
  updated: number;
  delayed: number;
  queue: number;
  active: number;
  backup: boolean;
};
const mib = (n: number) => (n / 1048576).toFixed(1) + " MiB";
export default function Diagnostics({ admin }: { admin: boolean }) {
  const [h, set] = useState<Health>();
  useEffect(() => {
    const read = () => {
      fetch("/api/health")
        .then((r) => (r.ok ? r.json() : undefined))
        .then(set)
        .catch(() => set(undefined));
    };
    read();
    const t = setInterval(read, 3000);
    return () => clearInterval(t);
  }, []);
  if (!h) return <p>Serverdaten nicht verfügbar</p>;
  const rows = {
    Serverlaufzeit:
      Math.floor(h.uptime / 3600) +
      " h " +
      (Math.floor(h.uptime / 60) % 60) +
      " min",
    "Prozess-CPU": h.cpu + " %",
    Prozessspeicher: mib(h.memory),
    "WebSocket-Clients": h.clients,
    Prüfschleife: "vor " + h.loop + " s",
    Alarmbewertung: "vor " + h.alarms + " s",
    "Letzte Prüfrückmeldung": h.updated
      ? new Date(h.updated * 1000).toLocaleTimeString("de-DE")
      : "–",
    Datenbank: h.database ? mib(h.bytes) : "Fehler",
    "Laufend / wartend / verzögert": [
      h.active,
      Math.max(h.queue - h.active, 0),
      h.delayed,
    ].join(" / "),
    "Automatische Sicherung": h.backup ? "Fehler" : "Kein Fehler gemeldet",
    "Adapter mit Lesefehlern":
      Object.entries(h.failed)
        .map(([k, v]) => k + " (" + v + ")")
        .join(", ") || "Keine",
  };
  return (
    <section className="account">
      <h2 className={h.ok ? "ok" : "error"}>
        {h.ok ? "Server aktiv" : "Überwachung gestört"}
      </h2>
      {Object.entries(rows).map(([k, v]) => (
        <div key={k} className="sectionTitle">
          <span>{k}</span>
          <b>{v}</b>
        </div>
      ))}
      {admin && (
        <p>
          <a
            style={{ color: "var(--accent)" }}
            href="/api/diagnostics.zip"
            download
          >
            Bereinigte Diagnose als ZIP speichern
          </a>
        </p>
      )}
    </section>
  );
}
