"use client";

import { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, X } from "lucide-react";
import clsx from "clsx";
import type { AdminTheme } from "@/lib/adminTheme";

interface Props {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "default";
  theme?: AdminTheme;
  onConfirm: () => void;
  onCancel: () => void;
}

export default function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel = "Potvrdit",
  cancelLabel = "Zrušit",
  variant = "danger",
  theme = "solid",
  onConfirm,
  onCancel,
}: Props) {
  const night = theme === "night";
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onCancel();
        return;
      }
      // Focus trap: Tab/Shift+Tab cyklí jen mezi prvky dialogu (WCAG 2.4.3).
      if (e.key === "Tab" && dialogRef.current) {
        const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const active = document.activeElement;
        if (e.shiftKey && active === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && active === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.15 }}
        >
          <div
            className="absolute inset-0 bg-slate-900/50 backdrop-blur-sm"
            onClick={onCancel}
            aria-hidden="true"
          />
          <motion.div
            ref={dialogRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-dialog-title"
            aria-describedby="confirm-dialog-desc"
            className={clsx(
              "relative rounded-2xl shadow-2xl w-full max-w-md border",
              night
                ? "bg-[#16151f] border-white/10"
                : "bg-white border-border-card"
            )}
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
          >
            <button
              type="button"
              onClick={onCancel}
              aria-label="Zavřít"
              className={clsx(
                "absolute top-3 right-3 p-1.5 rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
                night
                  ? "text-zinc-400 hover:bg-white/10 hover:text-zinc-100 focus-visible:ring-amber-400 focus-visible:ring-offset-[#16151f]"
                  : "text-text-secondary hover:bg-slate-100 hover:text-text-primary focus-visible:ring-amber-500 focus-visible:ring-offset-white"
              )}
            >
              <X className="w-4 h-4" />
            </button>

            <div className="p-6">
              <div className="flex items-start gap-4">
                <div
                  className={clsx(
                    "w-10 h-10 rounded-full flex items-center justify-center shrink-0",
                    variant === "danger"
                      ? night
                        ? "bg-red-500/15 text-red-400"
                        : "bg-red-100 text-danger"
                      : night
                        ? "bg-amber-400/15 text-amber-300"
                        : "bg-primary-light text-primary"
                  )}
                >
                  <AlertTriangle className="w-5 h-5" />
                </div>
                <div className="min-w-0 pr-4">
                  <h2
                    id="confirm-dialog-title"
                    className={clsx(
                      "text-lg font-semibold",
                      night ? "text-zinc-100" : "text-text-primary"
                    )}
                  >
                    {title}
                  </h2>
                  <p
                    id="confirm-dialog-desc"
                    className={clsx(
                      "text-sm mt-1 whitespace-pre-line",
                      night ? "text-zinc-400" : "text-text-secondary"
                    )}
                  >
                    {message}
                  </p>
                </div>
              </div>

              <div className="flex justify-end gap-3 mt-6">
                <button
                  type="button"
                  onClick={onCancel}
                  className={clsx(
                    "px-4 py-2 border rounded-xl transition-colors text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
                    night
                      ? "border-white/15 text-zinc-300 hover:bg-white/10 hover:text-zinc-100 focus-visible:ring-amber-400 focus-visible:ring-offset-[#16151f]"
                      : "border-border-card text-text-secondary hover:bg-slate-50 hover:text-text-primary focus-visible:ring-amber-500 focus-visible:ring-offset-white"
                  )}
                >
                  {cancelLabel}
                </button>
                <button
                  type="button"
                  onClick={onConfirm}
                  autoFocus
                  className={clsx(
                    "px-4 py-2 rounded-xl text-white transition-colors text-sm font-semibold shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
                    night ? "focus-visible:ring-offset-[#16151f]" : "focus-visible:ring-offset-white",
                    variant === "danger"
                      ? "bg-danger hover:bg-red-700 focus-visible:ring-red-500"
                      : "btn-warm focus-visible:ring-amber-500"
                  )}
                >
                  {confirmLabel}
                </button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
