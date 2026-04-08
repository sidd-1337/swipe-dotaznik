"use client";

import { useState, useRef, useEffect } from "react";
import { createPortal } from "react-dom";
import { Info } from "lucide-react";

interface InfoTooltipProps {
  text: string;
  size?: number;
}

export default function InfoTooltip({ text, size = 14 }: InfoTooltipProps) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [open]);

  useEffect(() => {
    if (open && ref.current) {
      const rect = ref.current.getBoundingClientRect();
      setPos({
        top: rect.top + window.scrollY,
        left: rect.left + rect.width / 2 + window.scrollX,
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
        className="inline-flex items-center justify-center text-gray-400 hover:text-gray-600 transition-colors ml-1 focus:outline-none"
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
              left: pos.left,
              transform: "translate(-50%, -100%)",
              marginTop: -8,
            }}
            className="z-[9999] w-64 px-3 py-2 bg-gray-800 text-white text-xs rounded-lg shadow-lg leading-relaxed pointer-events-none block"
          >
            {text}
            <span className="absolute top-full left-1/2 -translate-x-1/2 -mt-px block">
              <span className="block w-2 h-2 bg-gray-800 rotate-45 -translate-y-1" />
            </span>
          </span>,
          document.body
        )}
    </span>
  );
}
