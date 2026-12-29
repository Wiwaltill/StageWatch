import { useEffect, useRef, type ReactNode } from "react";

export function Overlay({ children, close, className = "" }: {
  children: ReactNode;
  close: () => void;
  className?: string;
}) {
  const box = useRef<HTMLDivElement>(null);
  const startedOutside = useRef(false);
  useEffect(() => {
    function escape(event: KeyboardEvent) {
      if (event.key !== "Escape" || event.isComposing || event.defaultPrevented ||
          document.querySelector("dialog[open]")) return;
      // The alarm layer may cover a form mounted later in the document.
      const layers = Array.from(document.querySelectorAll(".overlay"));
      layers.sort((a, b) => Number(getComputedStyle(a).zIndex) - Number(getComputedStyle(b).zIndex));
      if (layers.at(-1) !== box.current) return;
      event.stopImmediatePropagation();
      event.preventDefault();
      if (!event.repeat) close();
    }
    document.addEventListener("keydown", escape, true);
    return () => document.removeEventListener("keydown", escape, true);
  }, [close]);
  return (
    <div ref={box} className={("overlay " + className).trim()}
      onPointerDown={(e) => { startedOutside.current = e.target === e.currentTarget; }}
      onClick={(e) => {
        if (startedOutside.current && e.target === e.currentTarget) close();
        startedOutside.current = false;
      }}>
      {children}
    </div>
  );
}
