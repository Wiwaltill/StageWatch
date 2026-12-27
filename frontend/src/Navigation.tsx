import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  LayoutDashboard,
  SlidersHorizontal,
  Radio,
  Settings,
  ChevronDown,
  Monitor,
  Minimize,
  Sun,
  RefreshCw,
  Check,
} from "lucide-react";
import type { Production } from "./main";
import "./navigation.css";

const groups = [
  {
    label: "Übersicht",
    icon: LayoutDashboard,
    items: ["Dashboard", "Systemcheck", "Störungsprotokoll"],
  },
  {
    label: "Monitoring",
    icon: Radio,
    items: [
      "System",
      "Netzwerk",
      "Recording",
      "Signalwege",
      "Funk und Audio",
      "Licht und Timecode",
    ],
  },
  {
    label: "Konfiguration",
    icon: SlidersHorizontal,
    items: ["Produktionen", "Geräte", "Phasen", "Erwartungen"],
  },
  {
    label: "System",
    icon: Settings,
    items: ["Einstellungen", "Sicherungen", "Diagnose"],
  },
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
  updated,
}: Props) {
  const [open, show] = useState(""),
    [rotation, rotate] = useState(localStorage.rotate === "on"),
    [wake, keep] = useState(false),
    [now, tick] = useState(Date.now());
  const root = useRef<HTMLElement>(null);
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
    const sequence = ["Dashboard", ...groups[1].items];
    const t = setTimeout(
      () =>
        go(
          pages.indexOf(
            sequence[(sequence.indexOf(pages[page]) + 1) % sequence.length],
          ),
        ),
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
    <header className="topline">
      <button
        className="brand plain"
        onClick={() => {
          show("");
          go(0);
        }}
      >
        <Activity size={29} strokeWidth={2.6} />
        StageWatch
      </button>
      <nav ref={root} aria-label="Hauptnavigation">
        {groups.map(({ label, items, icon: Icon }) => (
          <div key={label} className="menuGroup">
            <button
              className={items.includes(pages[page]) ? "current" : ""}
              aria-expanded={open === label}
              onClick={() => show(open === label ? "" : label)}
            >
              <Icon />
              {label}
              <ChevronDown size={14} />
            </button>
            {open === label && (
              <div className="menuOptions">
                {items
                  .filter((t) => admin || t !== "Sicherungen")
                  .map((title) => (
                    <button
                      key={title}
                      aria-current={pages[page] === title ? "page" : undefined}
                      onClick={() => {
                        show("");
                        go(pages.indexOf(title));
                      }}
                    >
                      {title}
                      {title === "Störungsprotokoll" && alertCount > 0 && (
                        <b>{alertCount}</b>
                      )}
                      {pages[page] === title && <Check size={16} />}
                    </button>
                  ))}
              </div>
            )}
          </div>
        ))}
      </nav>
      <div className="tools">
        {status}
        <button
          aria-label="Vollbild"
          title="Monitoring-Modus"
          onClick={() => {
            show("");
            toggle();
          }}
        >
          <Monitor size={18} />
          Monitor
        </button>
      </div>
    </header>
  );
}
