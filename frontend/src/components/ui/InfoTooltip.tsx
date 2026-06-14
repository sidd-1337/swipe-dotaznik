"use client";

import { useState, useRef, useEffect } from "react";
import { createPortal } from "react-dom";
import { Info } from "lucide-react";

interface InfoTooltipProps {
  text: string;
  size?: number;
}

const TOOLTIP_WIDTH = 256; // matches w-64 (16rem)
const VIEWPORT_MARGIN = 8;

export default function InfoTooltip({ text, size = 14 }: InfoTooltipProps) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  const [pos, setPos] = useState<{
    top: number;
    tooltipLeft: number;
    arrowLeft: number;
  } | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  useEffect(() => {
    if (open && ref.current) {
      const rect = ref.current.getBoundingClientRect();
      const iconCenter = rect.left + rect.width / 2;
      const viewportW =
        document.documentElement.clientWidth || window.innerWidth;
      const minLeft = VIEWPORT_MARGIN;
      const maxLeft = viewportW - VIEWPORT_MARGIN - TOOLTIP_WIDTH;
      // Desired tooltip-left so the tooltip is centered above the icon.
      const unclamped = iconCenter - TOOLTIP_WIDTH / 2;
      // If viewport is narrower than tooltip + margins, fall back to minLeft.
      const tooltipLeftViewport =
        maxLeft < minLeft
          ? minLeft
          : Math.max(minLeft, Math.min(unclamped, maxLeft));
      // Arrow points at the icon center, expressed relative to tooltip left edge.
      const arrowLeft = iconCenter - tooltipLeftViewport;
      setPos({
        top: rect.top + window.scrollY,
        tooltipLeft: tooltipLeftViewport + window.scrollX,
        arrowLeft,
      });
    }
  }, [open]);

  return (
    <span className="relative inline-flex items-center" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        className="inline-flex items-center justify-center text-gray-500 hover:text-gray-600 transition-colors ml-1 rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500"
        aria-label="Info"
      >
        <Info style={{ width: size, height: size }} />
      </button>
      {open &&
        pos &&
        createPortal(
          <span
            style={{
              position: "absolute",
              top: pos.top,
              left: pos.tooltipLeft,
              width: TOOLTIP_WIDTH,
              transform: "translateY(-100%)",
              marginTop: -8,
            }}
            className="z-[9999] px-3 py-2 bg-gray-800 text-white text-xs rounded-lg shadow-lg leading-relaxed pointer-events-none block"
          >
            {text}
            <span
              className="absolute top-full block"
              style={{
                left: Math.max(8, Math.min(TOOLTIP_WIDTH - 8, pos.arrowLeft)),
                transform: "translateX(-50%)",
                marginTop: -1,
              }}
            >
              <span className="block w-2 h-2 bg-gray-800 rotate-45 -translate-y-1" />
            </span>
          </span>,
          document.body
        )}
    </span>
  );
}
