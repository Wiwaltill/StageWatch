import { useEffect, useState } from "react";
import type { Device } from "./main";
import "./magewell.css";

function Access({ d, snmp = false }: { d: Device; snmp?: boolean }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [protocol, setProtocol] = useState("SHA512");
  const [saved, setSaved] = useState(false);
  const path =
    (snmp ? "/api/snmp/" : "/api/magewell/") + d.production + "/" + d.id;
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
      if (snmp) setProtocol(result.protocol);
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
      {snmp && (
        <>
          <input type="hidden" name="level" value="authNoPriv" />
          <label>
            Authentifizierung
            <select
              name="protocol"
              value={protocol}
              onChange={(e) => setProtocol(e.target.value)}
            >
              <option value="SHA512">SHA512</option>
              <option value="SHA">SHA (SHA-1)</option>
            </select>
          </label>
        </>
      )}
      <label>
        Benutzername
        <input
          name="user"
          required
          minLength={snmp ? 1 : 3}
          maxLength={snmp ? 32 : 12}
          pattern={snmp ? undefined : "[a-zA-Z0-9_]+"}
        />
      </label>
      <label>
        {snmp ? "Authentifizierungspasswort" : "Passwort"}
        <input
          type="password"
          name="password"
          required
          minLength={snmp ? 8 : 1}
          maxLength={snmp ? 255 : 32}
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
      {snmp && saved && !d.stale && !d.maintenance && d.results.M4250 && (
        <small>
          {String(
            d.results.M4250.metrics.Hinweis ||
              (d.results.M4250.communication === "ok"
                ? "SNMP verbunden"
                : "SNMP nicht bestätigt"),
          )}
        </small>
      )}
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

export function SnmpAccess({
  devices,
  open,
}: {
  devices: Device[];
  open: (d: Device) => void;
}) {
  const items = devices.filter(
    (d) => d.checks.includes("M4250") && d.options.snmpVersion !== "2c",
  );
  if (!items.length) return null;
  return (
    <details className="snmpAccess">
      <summary>Netgear M4250 · SNMPv3-Zugangsdaten ({items.length})</summary>
      <p>
        Nur für Lesekonten mit SHA512 oder SHA und „Encryption: None“. Die
        Messwerte sind unverschlüsselt. Speichern aktiviert dieses lokale Profil
        für den jeweiligen Switch. Ohne manuelle Zuordnung erkennt StageWatch
        die zwölf Ports anhand eindeutiger Namen.
      </p>
      <div>
        {items.map((d) =>
          d.host ? (
            <Access key={d.production + "-" + d.id + "-" + d.host} d={d} snmp />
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
