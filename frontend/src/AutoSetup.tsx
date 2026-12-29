import React, { useRef, useState } from "react";
import { ScanLine, X } from "lucide-react";
import "./auto-setup.css";
import type { Device, Production } from "./main";

type Row = {
  id: number;
  name: string;
  group: "ready" | "problem" | "open";
  changed: boolean;
  detail: string;
};
type Report = { notes: string[]; rows: Row[] };

export function AutoSetup({
  name,
  active,
  devices,
  automatic,
  last,
  show,
  toggle,
  run,
  edit,
}: {
  name: string;
  active: boolean;
  devices: Device[];
  last?: Production["network_run"];
  automatic: boolean;
  show: boolean;
  toggle: (value: boolean) => Promise<unknown>;
  run: () => Promise<Report | false>;
  edit: (id: number) => void;
}) {
  const box = useRef<HTMLDialogElement>(null);
  const [report, setReport] = useState<Report>();
  const [busy, setBusy] = useState(false);
  // Keep the original setup result separate from live network observations.
  const networkErrors = new Set(
    devices
      .filter((d) => !d.maintenance && !d.stale && d.network === "error")
      .map((d) => d.id),
  );
  const groups = [
    ["open", "Zuordnung offen", "unknown"],
    ["offline", "Keine Netzwerkantwort", "error"],
    ["problem", "Meldung beim Einrichten", "warning"],
    ["ready", "Prüfung eingerichtet", "ok"],
  ] as const;
  async function start() {
    setBusy(true);
    try {
      const result = await run();
      if (result) setReport(result);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        onClick={() => {
          setReport(undefined);
          box.current?.showModal();
        }}
      >
        <ScanLine />
        Automatisch einrichten
      </button>
      <dialog
        className="setupPanel"
        ref={box}
        aria-label="Automatische Einrichtung"
        onClick={(e) => {
          if (busy || e.target !== e.currentTarget) return;
          const r = e.currentTarget.getBoundingClientRect();
          if (e.clientX < r.left || e.clientX >= r.right || e.clientY < r.top || e.clientY >= r.bottom)
            e.currentTarget.close();
        }}
        onCancel={(e) => {
          if (busy) e.preventDefault();
        }}
      >
        <div className="row">
          <h2 className="grow">{name} · Einrichtung</h2>
          <button
            aria-label="Einrichtung schließen"
            disabled={busy}
            onClick={() => box.current?.close()}
          >
            <X />
          </button>
        </div>
        {(active || automatic) && (
          <div>
            <label className="row">
              <input
                type="checkbox"
                checked={automatic}
                disabled={busy || (!automatic && show)}
                onChange={async (e) => {
                  setBusy(true);
                  try {
                    await toggle(e.target.checked);
                  } finally {
                    setBusy(false);
                  }
                }}
              />
              Netzsuche jede Minute
            </label>
            <small>
              {show || !active
                ? "Netzsuche pausiert"
                : automatic && last
                  ? new Date(last.stamp * 1000).toLocaleTimeString("de-DE") +
                    " · " +
                    last.notes.join(" · ") +
                    " · " +
                    last.added +
                    " neu"
                  : "Alle aktiven IPv4-Netze · Nur eindeutige Treffer · Pause während der Show"}
            </small>
          </div>
        )}
        {!active ? (
          <p>
            Aktiviere die Produktion unter „Produktionen“, sobald die Prüfziele
            freigegeben sind. Bis dahin bleiben alle Abfragen aus.
          </p>
        ) : show ? (
          <p>Die Einrichtung ist während der Show gesperrt.</p>
        ) : !report ? (
          <p>
            StageWatch gleicht vorhandene Geräte mit Bonjour, der lokalen
            Nachbartabelle, Mac-Apps, Companion und Show-Timer ab. Eindeutige
            Netzwerkadressen erhalten eine Ping-Prüfung. Eingetragene IPs
            bleiben erhalten. NDI-Ankündigungen und laufende MIDI- und
            Art-Net-Timecodes werden passiv geprüft. Keine Steuerbefehle.
          </p>
        ) : (
          <>
            <p role="status">
              {report.rows.filter((x) => x.changed).length} Änderungen
              gespeichert · {report.rows.length} Geräte geprüft
            </p>
            <small>{report.notes.join(" · ")}</small>
            {groups.map(([group, title, color]) => {
              const rows = report.rows.filter(
                (x) =>
                  (x.group !== "open" && networkErrors.has(x.id)
                    ? "offline"
                    : x.group) === group,
              );
              return (
                <details
                  key={group}
                  open={
                    (group === "problem" || group === "offline") &&
                    rows.length > 0
                  }
                >
                  <summary>
                    <b className={color}>{rows.length}</b> {title}
                  </summary>
                  <div className="setupResults">
                    {rows.map((x) => (
                      <button
                        key={x.id}
                        onClick={() => {
                          box.current?.close();
                          edit(x.id);
                        }}
                      >
                        <strong>
                          {x.name}
                          {x.changed ? " · Neu" : ""}
                        </strong>
                        <span>{x.detail}</span>
                      </button>
                    ))}
                  </div>
                </details>
              );
            })}
            <small>
              Netzwerkantworten werden live aktualisiert. Die übrigen Angaben
              stammen aus dem letzten Abgleich. Zum Bearbeiten ein Gerät
              auswählen.
            </small>
          </>
        )}
        {active && !show && (
          <button className="primary" disabled={busy} onClick={start}>
            {busy
              ? "Zuordnungen werden geprüft …"
              : report
                ? "Erneut prüfen"
                : "Automatische Einrichtung starten"}
          </button>
        )}
      </dialog>
    </>
  );
}
