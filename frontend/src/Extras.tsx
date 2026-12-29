import MagewellAccess, { SnmpAccess } from "./MagewellAccess";
import type { Device, State, Production, EventRow } from "./main";
import { desktop, native } from "./Desktop";

type Props = {
  p: Production;
  ds: Device[];
  s: State;
  events: EventRow[];
  page: number;
  go: (n: number) => void;
  local: boolean;
  admin: boolean;
  configure: () => void;
  open: (d: Device) => void;
};
export default function Extras({
  page,
  p,
  ds,
  events,
  s,
  go,
  local,
  admin,
  configure,
  open,
}: Props) {
  const ops = p.ops;
  const pending =
    page === 20 && !p.demo
      ? ds.filter((d) => !d.checks.length || d.pendingChecks?.length)
      : [];
  function missing(d: Device, k: string) {
    switch (k) {
      case "Mac-Prozess":
        return "App und Gerätetyp prüfen";
      case "NDI-Quelle":
        return "NDI-Sender wählen";
      case "NDI-Multiview":
        return "Lokalen Export freigeben";
      case "MIDI-Timecode":
        return "MIDI-Quelle wählen";
      case "ArtTimeCode":
      case "Agent · grandMA3":
      case "Agent · DMX-Key":
      case "grandMA3 OSC":
        return [
          !d.host && "Sender-IP",
          !d.options.listen_ip && "Empfangsadresse",
          k === "grandMA3 OSC" && !d.options.ma_port && "UDP-Port",
        ]
          .filter(Boolean)
          .join(", ");
      case "M4250":
        return !d.host
          ? "IP ergänzen"
          : d.options.snmpVersion === "2c"
            ? "Portindizes prüfen"
            : "SNMP-Leseprofil einrichten";
      case "Show-Timer":
      case "Timer-Client":
        return p.settings.timer_port
          ? "Display zuordnen"
          : "Show-Timer konfigurieren";
    }
    if (
      [
        "Ping",
        "TCP",
        "Sennheiser SR IEM G4",
        "Shure QLXD4",
        "Midas M32R",
        "QLab OSC",
      ].includes(k) ||
      (["Magewell", "BirdDog"].includes(k) &&
        d.options.decoderVia !== "companion")
    )
      return "IP ergänzen";
    return p.settings.companion && p.settings.companion_port
      ? "Companion-Zuordnung fehlt"
      : "Companion konfigurieren";
  }
  const lines = [
    ...ops.changes.map(
      (x) =>
        [
          x.stamp,
          "Phase",
          x.previous + " → " + x.target + " " + x.note,
        ] as const,
    ),
    ...ops.history.map(
      (x) =>
        [
          x.finished ?? x.started,
          "Systemcheck",
          x.target + " · " + (x.finished ? x.summary : "Gestartet"),
        ] as const,
    ),
    ...events.flatMap(
      (e) =>
        [
          [e.start, "Störung", e.name + " · " + e.reason],
          [e.ack, "Quittiert", e.name],
          [e.end, "Beendet", e.name + " · " + e.closure],
        ] as const,
    ),
  ]
    .filter((x) => x[0] != null)
    .sort((a, b) => b[0]! - a[0]!);
  return (
    <section
      className={
        page === 18
          ? "extra checklist"
          : page === 23
            ? "extra historyList"
            : page === 20
              ? "extra integrations"
              : page === 22
                ? "systemLayout"
                : "extra"
      }
    >
      {page === 18 && (
        <>
          <div className="views">
            <button onClick={() => go(4)}>
              Checkliste im Systemcheck ausfüllen
            </button>
            {admin && (
              <button onClick={() => go(6)}>Aufgaben bearbeiten</button>
            )}
          </div>
          {ops.plan.tasks.map((x) => (
            <div className="event" key={x.id}>
              <div>
                <strong>{x.title}</strong>
                <small>
                  {x.trade} · {x.owner} ·{" "}
                  {ops.plan.phases
                    .filter((y) => x.targets.includes(y.id))
                    .map((y) => y.name)
                    .join(", ")}
                </small>
                {x.description}
              </div>
            </div>
          ))}
          {!ops.plan.tasks.length && (
            <p>Noch keine manuellen Aufgaben angelegt.</p>
          )}
        </>
      )}
      {page === 20 && (
        <>
          {!p.demo && admin && (
            <button onClick={configure}>
              Companion und Show-Timer konfigurieren
            </button>
          )}
          {!p.demo && admin && local && (
            <>
              <MagewellAccess devices={ds} open={open} />
              <SnmpAccess devices={ds} open={open} />
            </>
          )}
          {!!pending.length && (
            <details open>
              <summary>Noch einzurichten · {pending.length} Geräte</summary>
              <div className="pendingDevices">
                {pending.map((d) => (
                  <button key={d.id} onClick={() => open(d)}>
                    <strong>{d.name}</strong>
                    <span>
                      {d.checks.length
                        ? [
                            ...new Set(
                              d.pendingChecks
                                ?.filter(
                                  (k) =>
                                    k !== "Ping" ||
                                    !d.pendingChecks?.includes("M4250"),
                                )
                                .map((k) => missing(d, k)),
                            ),
                          ].join(" · ")
                        : d.name === "grandMA3 DMX-Key"
                          ? "USB-Status am Licht-Mac fehlt"
                          : "Prüfung auswählen"}
                    </span>
                  </button>
                ))}
              </div>
            </details>
          )}
          {(p.demo ? ["Demo"] : s.adapters.filter((x) => x !== "Demo")).map(
            (c) => {
              const used = ds.filter((d) => d.checks.includes(c));
              return (
                <details className="integrationItem" key={c}>
                  <summary>
                    {c} · {used.length} Geräte
                    {used.some((d) => d.pendingChecks?.includes(c)) &&
                      " · " +
                        used.filter((d) => d.pendingChecks?.includes(c))
                          .length +
                        " offen"}
                  </summary>
                  <div className="views">
                    {used.map((x) => (
                      <button key={x.id} onClick={() => open(x)}>
                        {x.name}
                      </button>
                    ))}
                    {!used.length && (
                      <button onClick={() => go(1)}>
                        Zur Geräteverwaltung
                      </button>
                    )}
                  </div>
                </details>
              );
            },
          )}
        </>
      )}
      {page === 22 && (
        <>
          <section>
            <h2>StageWatch 1.1.0-rc.1</h2>
            <p>
              Lokales FOH-Monitoring · Entwicklungskandidat für Apple Silicon
            </p>
            {desktop && (
              <button onClick={() => native("help")}>
                Benutzerhandbuch öffnen
              </button>
            )}
          </section>
          <section>
            <h2>Gerätestatus</h2>{" "}
            <p>
              Online setzt einen bestätigten Betriebszustand voraus.
              Erreichbarkeit, Kommunikation, Betriebszustand und Signal lassen
              sich in der Geräteverwaltung getrennt prüfen.
            </p>
          </section>{" "}
        </>
      )}
      {page === 23 && (
        <>
          <h2>Letzte Änderungen in {p.name}</h2>
          <p>
            Phasen, Systemchecks und Störungsverlauf aus dem aktuellen
            Datenbestand. Ältere Störungen sind unter „Störungen“ abrufbar.
          </p>
          {lines.slice(0, 500).map(([time, title, body], i) => (
            <div className="event" key={i}>
              <small>{new Date(time! * 1000).toLocaleString("de-DE")}</small>
              <strong>{title}</strong>
              {body}
            </div>
          ))}
          {!lines.length && <p>Noch keine Ereignisse.</p>}
        </>
      )}
    </section>
  );
}
