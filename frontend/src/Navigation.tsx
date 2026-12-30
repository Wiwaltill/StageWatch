import React, { useEffect, useRef, useState } from "react";
import {
  Bell,
  Check,
  Monitor,
  Maximize,
  Minimize,
  Sun,
  RefreshCw,
  Settings,
  PanelsTopLeft,
  ExternalLink,
} from "lucide-react";
import { desktop, native, localAction } from "./Desktop";
import type { Production } from "./main";
import "./navigation.css";

const groups = [
  { label: "Übersicht", items: [0, 4, 3, 23] },
  { label: "Monitoring", items: [7, 15, 14, 17, 8, 10, 9] },
  { label: "Produktion", items: [2, 1, 6, 5, 18, 20] },
  { label: "System", items: [11, 21, 12, 13, 22] },
];
type Props = {
  pages: string[];
  page: number;
  go: (n: number) => void;
  live: boolean;
  monitor: boolean;
  toggle: () => void;
  p: Production;
  alertCount: number;
  halt: boolean;
  updated: number;
  admin: boolean;
  login?: () => void;
};
export default function Navigation({
  pages,
  page,
  go,
  live,
  monitor,
  toggle,
  p,
  alertCount,
  halt,
  admin,
  login,
  updated,
}: Props) {
  const [open, show] = useState(""),
    [rotation, rotate] = useState(localStorage.rotate === "on"),
    [wake, keep] = useState(false),
    [now, tick] = useState(Date.now());
  const root = useRef<HTMLElement>(null);
  // The navigation wraps on tablets and changes height with text scaling.
  React.useLayoutEffect(() => {
    const header = root.current;
    if (!header || monitor) return;
    const style = document.documentElement.style;
    const measure = () =>
      style.setProperty(
        "--navigation-height",
        header.getBoundingClientRect().height + "px",
      );
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(header);
    return () => {
      observer.disconnect();
      style.removeProperty("--navigation-height");
    };
  }, [monitor]);
  useEffect(() => {
    function close(e: PointerEvent) {
      if (!root.current?.contains(e.target as Node)) show("");
    }
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") show("");
    }
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("keydown", escape);
    };
  }, []);
  useEffect(() => {
    if (!monitor) return;
    tick(Date.now());
    let lock: WakeLockSentinel | undefined;
    let stopped = false;
    async function request() {
      if (!navigator.wakeLock || document.hidden) return;
      try {
        const item = await navigator.wakeLock.request("screen");
        if (stopped) {
          void item.release();
          return;
        }
        lock = item;
        keep(true);
        item.addEventListener("release", () => keep(false));
      } catch {
        keep(false);
      }
    }
    void request();
    const clock = setInterval(() => tick(Date.now()), 1000);
    document.addEventListener("visibilitychange", request);
    return () => {
      stopped = true;
      void lock?.release();
      keep(false);
      clearInterval(clock);
      document.removeEventListener("visibilitychange", request);
    };
  }, [monitor]);
  useEffect(() => {
    if (!monitor || !rotation || halt || !live) return;
    const sequence = [0, ...groups[1].items];
    const t = setTimeout(
      () => go(sequence[(sequence.indexOf(page) + 1) % sequence.length]),
      20000,
    );
    return () => clearTimeout(t);
  }, [monitor, rotation, halt, page, live]);
  const status = (
    <span className={live ? "ok" : "error"}>
      <i />
      {live ? "Verbunden" : "Getrennt"}
    </span>
  );
  if (monitor)
    return (
      <div className="monbar">
        <div>
          <b>
            {p.name}{" "}
            {p.demo ? "· DEMO" : p.mode === "active" ? "" : "· INAKTIV"}
          </b>
          <small>
            {p.ops.plan.phases.find((x) => x.id === p.ops.active)?.name} ·{" "}
            {pages[page]}
          </small>
        </div>
        <div>
          {status}
          <small>{alertCount} offene Meldungen</small>
        </div>
        <div>
          <b>{new Date(now).toLocaleTimeString("de-DE")}</b>
          <small>
            Aktualisiert ·{" "}
            {new Date(updated * 1000).toLocaleTimeString("de-DE")}
          </small>
        </div>
        <div className="monActions">
          {wake && <Sun aria-label="Wachhalten aktiv" size={16} />}
          <button
            aria-pressed={rotation}
            onClick={() => {
              localStorage.rotate = rotation ? "off" : "on";
              rotate(!rotation);
            }}
            title="Seitenwechsel alle 20 Sekunden"
          >
            <RefreshCw size={17} />
            {!rotation ? "Wechsel aus" : halt || !live ? "Pausiert" : "20 s"}
          </button>
          <button onClick={toggle} aria-label="Monitor beenden">
            <Minimize size={18} />
          </button>
        </div>
      </div>
    );
  return (
    <header className="topline" ref={root}>
      <button
        className="brand plain"
        onClick={() => {
          show("");
          go(0);
        }}
      >
        <svg
          viewBox="0 0 42 36"
          fill="none"
          stroke="currentColor"
          strokeWidth="3.3"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M1 21h5l3-5 5 10 5-23 6 30 5-20 4 8h7" />
        </svg>
        StageWatch
      </button>
      <nav aria-label="Hauptnavigation">
        {groups.map(({ label, items }) => (
          <div key={label} className="menuGroup">
            <button
              className={items.includes(page) ? "current" : ""}
              aria-expanded={open === label}
              onClick={() => show(open === label ? "" : label)}
            >
              {label}
            </button>
            {open === label && (
              <div className="menuOptions">
                {items
                  .filter((n) => admin || (n !== 12 && n !== 21))
                  .map((n) => (
                    <button
                      key={n}
                      aria-label={pages[n]}
                      aria-current={page === n ? "page" : undefined}
                      onClick={() => {
                        show("");
                        go(n);
                      }}
                    >
                      {pages[n]}
                      {n === 3 && alertCount > 0 && <b>{alertCount}</b>}
                      {page === n && <Check />}
                    </button>
                  ))}
              </div>
            )}
          </div>
        ))}
      </nav>
      <div className="tools">
        {login && <button className="guestLogin" onClick={login}>Anmelden</button>}
        {status}
        <button
          className="notify"
          aria-label="Benachrichtigungen"
          title="Störungen anzeigen"
          onClick={() => {
            show("");
            go(3);
          }}
        >
          <Bell />
          {alertCount > 0 && <b>{alertCount}</b>}
        </button>
        <button
          aria-label="Vollbild"
          title="Vollbild"
          onClick={() => {
            show("");
            if (desktop) native("fullscreen");
            else toggle();
          }}
        >
          <Maximize />
        </button>
        <button
          aria-label="Benutzermenü"
          aria-expanded={open === "user"}
          title="Konto, Darstellung und Alarme"
          onClick={() => show(open === "user" ? "" : "user")}
        >
          <Settings />
        </button>
        {open === "user" && (
          <div className="menuOptions" onClick={() => show("")}>
            <button onClick={() => go(11)}>Mein Konto</button>
            {desktop && (
              <button onClick={() => native("preferences")}>
                Mac-Einstellungen
              </button>
            )}
            <button onClick={() => localAction("alarm")}>
              <Bell />
              Alarme und Test
            </button>
            <button
              onClick={() => {
                go(0);
                localAction("layouts");
              }}
            >
              <PanelsTopLeft />
              Dashboard anpassen
            </button>
            <button onClick={toggle}>
              <Monitor />
              Monitoring-Modus
            </button>
            {desktop && (
              <button onClick={() => native("new")}>
                <ExternalLink />
                In neuem Fenster öffnen
              </button>
            )}
          </div>
        )}
      </div>
    </header>
  );
}
