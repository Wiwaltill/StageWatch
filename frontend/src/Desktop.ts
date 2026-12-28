import { useEffect, useRef, useState } from "react";

type Preferences = {
  scale?: number;
  font?: number;
  density?: string;
  animations?: boolean;
  dashboardMinutes?: number;
  sound?: boolean;
  subtle?: boolean;
  loadLastProduction?: boolean;
};
type DesktopState = {
  page: number;
  production: number;
  layout: string;
  id: string;
  preferences: Preferences;
  active: boolean;
  primary: boolean;
  floating: boolean;
};
declare global {
  interface Window {
    stagewatchDesktop?: DesktopState;
    webkit?: {
      messageHandlers?: {
        stagewatch?: { postMessage: (value: object) => void };
      };
    };
  }
}
export const desktop = window.stagewatchDesktop;
export function native(action: string, fields: Record<string, unknown> = {}) {
  if (desktop)
    window.webkit?.messageHandlers?.stagewatch?.postMessage({
      action,
      ...fields,
    });
}
export function localAction(action: string) {
  window.dispatchEvent(
    new CustomEvent("stagewatch-command", { detail: { action } }),
  );
}
export function useCommand(handle: (action: string) => void) {
  const ref = useRef(handle);
  ref.current = handle;
  useEffect(() => {
    function run(e: Event) {
      const action = (e as CustomEvent).detail?.action;
      if (typeof action === "string") ref.current(action);
    }
    window.addEventListener("stagewatch-command", run);
    return () => window.removeEventListener("stagewatch-command", run);
  }, []);
}
export function useDesktop() {
  const [prefs, setPrefs] = useState<Preferences>(desktop?.preferences ?? {});
  const [active, show] = useState(desktop?.active ?? true);
  useEffect(() => {
    if (!desktop) return;
    function receive(e: Event) {
      const d = (e as CustomEvent).detail;
      if (d.action === "preferences") setPrefs(d.preferences);
      if (d.action === "window") show(d.active);
    }
    window.addEventListener("stagewatch-command", receive);
    return () => window.removeEventListener("stagewatch-command", receive);
  }, []);
  useEffect(() => {
    if (!desktop) return;
    const root = document.documentElement;
    root.style.setProperty("--type-scale", String(prefs.font ?? 1));
    root.style.setProperty("--foh-scale", String(prefs.font ?? 1));
    root.dataset.density = prefs.density ?? "Normal";
    root.dataset.animations = String(prefs.animations ?? false);
    root.dataset.subtle = String(prefs.subtle ?? false);
  }, [prefs]);
  return { prefs, active };
}
