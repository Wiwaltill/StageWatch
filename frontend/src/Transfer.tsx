import React, { useState } from "react";
import { Copy, Download, Upload } from "lucide-react";
import type { Production } from "./main";
import "./transfer.css";

export default function Transfer({ p }: { p: Production }) {
  const [title, rename] = useState(""),
    [history, include] = useState(false),
    [file, select] = useState<File | null>(null);
  const [busy, wait] = useState(false),
    [message, notify] = useState(""),
    [failed, error] = useState(false);
  const name = title.trim();
  async function perform(action: "copy" | "import" | "export") {
    wait(true);
    notify("");
    error(false);
    try {
      let path = "/api/transfer/" + p.id + "?history=" + history;
      let options: RequestInit = { cache: "no-store" };
      if (action !== "export") {
        path =
          "/api/transfer/" +
          (action === "copy" ? p.id + "/copy" : "import") +
          "?name=" +
          encodeURIComponent(name);
        if (action === "import" && (!file || file.size > 8 * 1024 * 1024))
          throw Error("Bitte eine JSON-Datei bis 8 MiB wählen.");
        options = {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: action === "import" ? file : null,
        };
      }
      const response = await fetch(path, options);
      if (!response.ok) {
        const body = await response.json();
        throw Error(
          typeof body.detail === "string"
            ? body.detail
            : "Transfer fehlgeschlagen.",
        );
      }
      if (action === "export") {
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement("a");
        link.href = url;
        link.download = "StageWatch-" + p.id + ".json";
        document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 30000);
        notify("Download für „" + p.name + "“ angefordert.");
      } else {
        const result = await response.json();
        notify(
          "„" +
            result.name +
            "“ als " +
            (result.demo ? "Demo" : "Entwurf") +
            " angelegt. Über die Produktionsauswahl öffnen.",
        );
        rename("");
      }
    } catch (e) {
      error(true);
      notify(
        e instanceof Error && !(e instanceof TypeError)
          ? e.message
          : "Transfer fehlgeschlagen. Serververbindung prüfen.",
      );
    } finally {
      wait(false);
    }
  }
  return (
    <details className="swTransfer">
      <summary>Produktion kopieren, exportieren oder importieren</summary>
      <p>
        Ausgewählt ist „{p.name}“. Reale Kopien starten als Entwurf. Demos
        bleiben simuliert. Bestehende Produktionen bleiben erhalten.
      </p>
      <div>
        <div className="transferActions">
          <h3>JSON-Export</h3>
          <label>
            <input
              type="checkbox"
              checked={history}
              disabled={busy}
              onChange={(e) => include(e.target.checked)}
            />{" "}
            Abgeschlossene Störungen einschließen
          </label>
          <button
            type="button"
            onClick={() => perform("export")}
            disabled={busy}
          >
            <Download />
            Exportieren
          </button>
          <small>
            Enthält Netzadressen und Freitexte. Datei vertraulich behandeln.
          </small>
        </div>
        <div className="transferActions">
          <h3>Neue Produktion</h3>
          <label>
            Neuer Name
            <input
              type="text"
              maxLength={80}
              disabled={busy}
              placeholder="Beim Import optional"
              value={title}
              onChange={(e) => rename(e.target.value)}
            />
          </label>
          <button
            type="button"
            onClick={() => perform("copy")}
            disabled={busy || !name}
          >
            <Copy />
            Aus Auswahl kopieren
          </button>
          <label>
            Oder Datei auswählen
            <input
              type="file"
              accept=".json,application/json"
              disabled={busy}
              onChange={(e) => select(e.target.files?.[0] || null)}
            />
          </label>
          <button
            type="button"
            onClick={() => perform("import")}
            disabled={busy || !file}
          >
            <Upload />
            Datei importieren
          </button>
        </div>
      </div>
      <p role="status" className={failed ? "warning" : "unknown"}>
        {busy ? "Transfer läuft …" : message}
      </p>
    </details>
  );
}
