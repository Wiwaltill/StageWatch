import React, { useRef, useState } from "react";
import type { Production } from "./main";

type Surface = { id: string; name: string; connected: boolean };
type Result = { devices: Surface[]; persistent?: boolean; added: number };

export async function surfaces(
  p: Production,
  token = "",
  assign = false,
  forget = false,
): Promise<Result> {
  const { companion, companion_port } = p.settings;
  const r = await fetch("/api/surfaces/" + p.id, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      origin: "http://" + companion + ":" + companion_port,
      token,
      assign,
      forget,
    }),
  });
  const data = await r.json();
  if (!r.ok)
    throw new Error(
      typeof data.detail === "string" ? data.detail : "Keine Lesefreigabe",
    );
  return data;
}

export function SurfaceAccess({ p }: { p: Production }) {
  const field = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [list, setList] = useState<Surface[]>([]);
  async function test(forget = false) {
    if (!field.current || busy) return;
    setBusy(true);
    setList([]);
    setStatus(forget ? "Entferne Zugang …" : "Prüfe Leserechte …");
    try {
      const token = field.current.value.trim();
      field.current.value = "";
      const r = await surfaces(p, forget ? "" : token, !forget, forget);
      if (forget) {
        setStatus("Lokaler Zugang für diese Adresse entfernt.");
        return;
      }
      setList(r.devices);
      setStatus(
        (r.persistent ? "Lokal gespeichert. " : "Bis zum Neustart aktiv. ") +
          r.devices.filter((x) => x.connected).length +
          " von " +
          r.devices.length +
          " verbunden · " +
          r.added +
          " hinzugefügt oder zugeordnet",
      );
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Abruf fehlgeschlagen");
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="surfaceAccess">
      <summary>Companion-Surfaces</summary>
      <div className="optionFields">
        {p.mode !== "active" ||
        !p.settings.companion ||
        !p.settings.companion_port ? (
          <small>
            Zuerst die Produktion aktivieren und die Companion-Adresse
            speichern.
          </small>
        ) : (
          <>
            <small>
              Gespeicherter Server · http://{p.settings.companion}:
              {p.settings.companion_port} · Nur in einem vertrauenswürdigen Netz
              verwenden. Companion empfängt den Token über unverschlüsseltes
              HTTP. Für den ATEM-Import bei der automatischen Einrichtung zusätzlich Lesezugriff auf Verbindungen erlauben.
            </small>
            <small>
              Alle 30 Sekunden außerhalb der Show. Getrennte Surfaces bleiben
              erhalten. Nur automatisch angelegte, unveränderte Surfaces ohne
              Verweise werden nach zweimaligem Fehlen entfernt.
            </small>
            <label>
              Companion-Lesetoken
              <input
                type="password"
                autoComplete="off"
                ref={field}
                disabled={busy}
                placeholder="Leer lassen für gespeicherten Zugang"
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    void test();
                  }
                }}
              />
            </label>
            <small>
              Nur Leserecht vergeben. Die installierte Mac-App speichert den
              geprüften Key unverschlüsselt in einer privaten Datei deines
              Benutzerkontos.
            </small>
            <button type="button" disabled={busy} onClick={() => void test()}>
              Jetzt synchronisieren
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    "Lokalen Key für diese Companion-Adresse für alle Produktionen entfernen?",
                  )
                )
                  void test(true);
              }}
            >
              Lokalen Key entfernen
            </button>
            <small role="status">{status}</small>
            {list.map((x) => (
              <div key={x.id}>
                {x.name} · {x.connected ? "Verbunden" : "Getrennt"}
              </div>
            ))}
          </>
        )}
      </div>
    </details>
  );
}

export function SurfaceChoice({
  p,
  initial,
  local,
}: {
  p: Production;
  initial: string;
  local: boolean;
}) {
  const [list, setList] = useState<Surface[]>([]);
  const [status, setStatus] = useState("");
  const [id, setId] = useState(initial);
  const [busy, setBusy] = useState(false);
  async function load() {
    setBusy(true);
    try {
      const r = await surfaces(p);
      setList(r.devices);
      setStatus(r.devices.length ? "" : "Keine Oberflächen gefunden");
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Abruf fehlgeschlagen");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      {local && (
        <button type="button" disabled={busy} onClick={load}>
          Surfaces laden
        </button>
      )}
      {status && <small>{status}</small>}
      {list.length > 0 && (
        <label>
          Companion-Gerät
          <select value={id} onChange={(e) => setId(e.target.value)}>
            <option value="">
              Automatische Zuordnung beim nächsten Abgleich
            </option>
            {id && !list.some((x) => x.id === id) && (
              <option value={id}>Bisherige Zuordnung</option>
            )}
            {list.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name} · {x.connected ? "Verbunden" : "Getrennt"} ·{" "}
                {x.id.slice(-5)}
              </option>
            ))}
          </select>
        </label>
      )}
      <details>
        <summary>
          {id ? "Surface-ID hinterlegt" : "Surface-ID manuell eingeben"}
        </summary>
        <input
          aria-label="Surface-ID"
          name="instance"
          value={id}
          onChange={(e) => setId(e.target.value)}
        />
      </details>
    </>
  );
}
