import { useEffect, useState } from "react";
import type { Device } from "./main";
import "./magewell.css";

function Access({ d }: { d: Device }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const path = "/api/magewell/" + d.production + "/" + d.id;
  const host = d.host;
  async function send(action: string, fields = {}, signal?: AbortSignal) {
    setBusy(true);
    try {
      const response = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, host, ...fields }),
        signal,
      });
      const result = await response.json();
      if (signal?.aborted) return;
      if (!response.ok) {
        setMessage(
          typeof result.detail === "string"
            ? result.detail
            : "Zugriff nicht möglich",
        );
        return;
      }
      setSaved(result.saved);
      setMessage(
        result.saved
          ? (result.persistent
              ? "Lokal gespeichert"
              : "Bis zum Neustart gespeichert") +
              (action === "save"
                ? " · Prüfung im nächsten aktiven Durchlauf"
                : "")
          : "Kein Zugang hinterlegt",
      );
    } catch {
      if (!signal?.aborted) setMessage("Server nicht erreichbar");
    } finally {
      if (!signal?.aborted) setBusy(false);
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    void send("status", {}, controller.signal);
    return () => controller.abort();
  }, [path, host]);
  return (
    <form
      autoComplete="off"
      onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const fields = Object.fromEntries(new FormData(form));
        form.reset();
        void send("save", fields);
      }}
    >
      <strong>{d.name}</strong>
      <small>{host}</small>
      <label>
        Benutzername
        <input
          name="user"
          required
          minLength={3}
          maxLength={12}
          pattern="[a-zA-Z0-9_]+"
        />
      </label>
      <label>
        Passwort
        <input
          type="password"
          name="password"
          required
          maxLength={32}
          autoComplete="new-password"
        />
      </label>
      <div>
        <button disabled={busy}>Speichern</button>
        {saved && (
          <button type="button" disabled={busy} onClick={() => send("forget")}>
            Zugang entfernen
          </button>
        )}
      </div>
      <small role="status">{message}</small>
    </form>
  );
}

export default function MagewellAccess({
  devices,
  open,
}: {
  devices: Device[];
  open: (d: Device) => void;
}) {
  const items = devices.filter(
    (d) =>
      d.checks.includes("Magewell") && d.options.decoderVia !== "companion",
  );
  if (!items.length) return null;
  return (
    <details className="magewellAccess">
      <summary>Magewell · Zugangsdaten ({items.length})</summary>
      <p>
        Nur für die Statusabfrage. Das Anmeldeverfahren überträgt einen
        wiederverwendbaren Passwortwert per HTTP. Nur im vertrauenswürdigen Netz
        verwenden.
      </p>
      <div>
        {items.map((d) =>
          d.host ? (
            <Access key={d.production + "-" + d.id + "-" + d.host} d={d} />
          ) : (
            <button key={d.id} onClick={() => open(d)}>
              {d.name} · IP ergänzen
            </button>
          ),
        )}
      </div>
    </details>
  );
}
