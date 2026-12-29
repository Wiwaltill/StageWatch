import React, { useEffect, useRef, useState } from "react";
import type { Device } from "./main";

type Status = {
  saved: boolean;
  rejected: boolean;
  unconfirmed: boolean;
  mismatch: boolean;
  persistent: boolean;
  uid: string;
  name: string;
};

export function QLabAccess({ d }: { d: Device }) {
  const input = useRef<HTMLInputElement>(null);
  const [status, setStatus] = useState<Status>();
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const port = d.options.qlab_port || "53000";
  const workspace = d.options.qlab_workspace || "";

  async function send(action: "status" | "save" | "forget") {
    const field = input.current;
    const passcode = action === "save" ? field?.value : undefined;
    if (action === "save" && field?.form) {
      const current = new FormData(field.form);
      if ((current.get("opt.qlab_port") || "53000") !== port ||
          (current.get("opt.qlab_workspace") || "") !== workspace) {
        setNote("Port und Workspace zuerst im Gerät speichern.");
        return;
      }
    }
    if (action === "save" && !/^[0-9]{4}$/.test(passcode || "")) {
      setNote("Bitte vier Ziffern eingeben.");
      return;
    }
    if (field) field.value = "";
    setBusy(true);
    setNote("");
    try {
      const response = await fetch(`/api/qlab/${d.production}/${d.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action, host: d.host, port, workspace, uid: status?.uid, passcode,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        setNote(typeof result.detail === "string" ? result.detail : "Zugriff verweigert.");
        return;
      }
      setStatus(result);
      if (action === "save") setNote("Gespeichert. Die nächste Prüfung meldet den Lesezugriff.");
      if (action === "forget") setNote("Passcode entfernt.");
    } catch {
      setNote("Lokaler Server nicht erreichbar.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => { void send("status"); }, []);
  return (
    <div className="qlabAccess">
      <strong>QLab-Passcode · nur auf diesem Mac</strong>
      <p>In QLab unter Network → OSC Access einen eigenen Passcode mit „View“ anlegen.
        „Edit“ und „Control“ ausgeschaltet lassen.</p>
      {status && (
        <>
          <p>{status.uid ? `Workspace · ${status.name}` : "Kein eindeutiger aktueller Workspace. QLab öffnen und Status aktualisieren."}</p>
          <small>
            {status.rejected ? "QLab hat die Anmeldung abgelehnt. Passcode und View-Recht prüfen."
              : status.unconfirmed ? "Anmeldung nicht bestätigt. Bitte den View-Passcode einmal neu speichern."
              : status.mismatch ? "Der gespeicherte Passcode gehört zu einem anderen Workspace."
              : status.saved ? (status.persistent ? "Lokal hinterlegt" : "Bis zum Neustart hinterlegt")
              : "Kein Passcode hinterlegt"}
          </small>
          {status.uid && (
            <label>
              Vierstelliger Passcode
              <input ref={input} type="password" autoComplete="new-password"
                inputMode="numeric" maxLength={4} disabled={busy}
                onKeyDown={(e) => {
                  if (e.key === "Enter") { e.preventDefault(); void send("save"); }
                }} />
            </label>
          )}
        </>
      )}
      <div className="qlabActions">
        {status?.uid && <button type="button" disabled={busy} onClick={() => send("save")}>Passcode speichern</button>}
        <button type="button" disabled={busy} onClick={() => send("status")}>Status aktualisieren</button>
        {status?.saved && <button type="button" disabled={busy} onClick={() => send("forget")}>Passcode entfernen</button>}
      </div>
      <small role="status">{note}</small>
    </div>
  );
}
