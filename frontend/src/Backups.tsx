import React, { useEffect, useState } from "react";
type FileInfo = { stamp: number; name: string; size: number };
type Index = {
  policy: { keep: number; hours: number };
  files: FileInfo[];
  error?: string;
};
export default function Backups({ create = false }: { create?: boolean }) {
  const [index, set] = useState<Index>(),
    [message, notify] = useState(""),
    [busy, wait] = useState(false);
  async function run(route = "", body?: object) {
    wait(true);
    try {
      const r = await fetch("/api/backups" + route, {
        method: body ? "POST" : "GET",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const value = await r.json();
      if (!r.ok) throw Error(value.detail);
      if (!body) set(value);
      else if (value.safety) {
        alert(
          "Wiederherstellung abgeschlossen. Vorheriger Stand gesichert als " +
            value.safety +
            ". Bitte neu anmelden.",
        );
        location.reload();
      } else {
        notify(
          route.endsWith("check")
            ? "Integritätsprüfung bestanden"
            : "Gespeichert",
        );
        await run();
      }
    } catch (e) {
      notify(String(e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    void run();
  }, []);
  useEffect(() => {
    if (create) void run("", {});
  }, [create]);
  return (
    <div className="systemLayout">
      <section>
        <h2>Lokale Datenbank</h2>
        <p>
          Manuelle Kopien und Sicherungen vor einer Wiederherstellung bleiben
          erhalten. Automatische Sicherungen rotieren separat.
        </p>
        {index && (
          <>
            <form
              className="credentials"
              onSubmit={(e) => {
                e.preventDefault();
                void run(
                  "/policy",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <label>
                Intervall in Stunden · 0 deaktiviert
                <input
                  name="hours"
                  defaultValue={index.policy.hours}
                  type="number"
                  min={0}
                  max={720}
                  required
                />
              </label>
              <label>
                Automatische Kopien behalten
                <input
                  name="keep"
                  defaultValue={index.policy.keep}
                  type="number"
                  min={1}
                  max={100}
                  required
                />
              </label>
              <button disabled={busy}>Regeln speichern</button>
            </form>
            <button
              style={{ marginTop: 16 }}
              disabled={busy}
              className="primary"
              onClick={() => run("", {})}
            >
              Jetzt sichern
            </button>
            {index.error && (
              <p className="error">
                Automatische Sicherung fehlgeschlagen · {index.error}
              </p>
            )}
          </>
        )}
        <p role="status">{message}</p>
      </section>
      <section>
        <h2>Vorhandene Sicherungen</h2>
        {index && !index.files.length && (
          <p>Noch keine Sicherungen vorhanden.</p>
        )}
        {index?.files.map((f) => (
          <div
            key={f.name}
            className="sectionTitle"
            style={{ paddingBlock: 10 }}
          >
            <span>
              {new Date(f.stamp * 1000).toLocaleString("de-DE")} ·{" "}
              {f.name.startsWith("auto")
                ? "Automatisch"
                : f.name.startsWith("manual")
                  ? "Manuell"
                  : "Vor Wiederherstellung"}
              <small>{Math.ceil(f.size / 1024)} KB</small>
            </span>
            <button
              disabled={busy}
              onClick={() => run("/" + f.name + "/check", {})}
            >
              Prüfen
            </button>
            <button
              disabled={busy}
              onClick={() => {
                if (
                  confirm(
                    "Alle Produktionen durch den Stand vom " +
                      new Date(f.stamp * 1000).toLocaleString("de-DE") +
                      " ersetzen? StageWatch sichert vorher die aktuelle Datenbank. Die Konten bleiben erhalten.",
                  ) &&
                  prompt(
                    "Alle Sitzungen enden, reale Produktionen wechseln in den Entwurf. Zum Fortfahren ERSETZEN eingeben.",
                  ) === "ERSETZEN"
                )
                  void run("/" + f.name + "/restore", {
                    confirm: f.name,
                    replace: true,
                  });
              }}
            >
              Wiederherstellen
            </button>
          </div>
        ))}
      </section>
    </div>
  );
}
