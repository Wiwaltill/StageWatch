import React, { useRef, useState } from "react";
import { ScanLine, X } from "lucide-react";
import "./auto-setup.css";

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
  run,
  edit,
}: {
  name: string;
  active: boolean;
  run: () => Promise<Report | false>;
  edit: (id: number) => void;
}) {
  const box = useRef<HTMLDialogElement>(null);
  const [report, setReport] = useState<Report>();
  const [busy, setBusy] = useState(false);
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
        {!active ? (
          <p>
            Aktiviere die Produktion unter „Produktionen“, sobald die Prüfziele
            freigegeben sind. Bis dahin bleiben alle Abfragen aus.
          </p>
        ) : !report ? (
          <p>
            StageWatch liest lokale Apps, Companion und Show-Timer aus und
            speichert eindeutige Zuordnungen in dieser Produktion. Für Router
            und Docks mit bereits hinterlegter privater IP wird Ping
            eingerichtet. Kein Netzwerkscan, keine Steuerbefehle.
          </p>
        ) : (
          <>
            <p role="status">
              {report.rows.filter((x) => x.changed).length} Änderungen
              gespeichert · {report.rows.length} Geräte geprüft
            </p>
            <small>{report.notes.join(" · ")}</small>
            {(["open", "problem", "ready"] as const).map((group) => {
              const rows = report.rows.filter((x) => x.group === group);
              return (
                <details
                  key={group}
                  open={group === "problem" && rows.length > 0}
                >
                  <summary>
                    <b
                      className={
                        group === "open"
                          ? "unknown"
                          : group === "problem"
                            ? "warning"
                            : "ok"
                      }
                    >
                      {rows.length}
                    </b>{" "}
                    {group === "open"
                      ? "Zuordnung offen"
                      : group === "problem"
                        ? "Prüfung eingerichtet, Meldung vorhanden"
                        : "Prüfung eingerichtet"}
                  </summary>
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
                </details>
              );
            })}
            <small>
              Stand beim Einrichten. Den aktuellen Betrieb zeigt die
              Geräteliste. Zum Bearbeiten ein Gerät auswählen.
            </small>
          </>
        )}
        {active && (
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
