"use client";

import { useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, X } from "lucide-react";
import clsx from "clsx";

interface Props {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "default";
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
  onConfirm,
  onCancel,
}: Props) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
      else if (e.key === "Enter") onConfirm();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel, onConfirm]);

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
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-dialog-title"
            className="relative bg-white rounded-2xl shadow-2xl w-full max-w-md border border-border-card"
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
          >
            <button
              type="button"
              onClick={onCancel}
              aria-label="Zavřít"
              className="absolute top-3 right-3 p-1.5 rounded-lg text-text-secondary hover:bg-slate-100 hover:text-text-primary transition-colors"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="p-6">
              <div className="flex items-start gap-4">
                <div
                  className={clsx(
                    "w-10 h-10 rounded-full flex items-center justify-center shrink-0",
                    variant === "danger"
                      ? "bg-red-100 text-danger"
                      : "bg-primary-light text-primary"
                  )}
                >
                  <AlertTriangle className="w-5 h-5" />
                </div>
                <div className="min-w-0 pr-4">
                  <h2
                    id="confirm-dialog-title"
                    className="text-lg font-semibold text-text-primary"
                  >
                    {title}
                  </h2>
                  <p className="text-sm text-text-secondary mt-1 whitespace-pre-line">
                    {message}
                  </p>
                </div>
              </div>

              <div className="flex justify-end gap-3 mt-6">
                <button
                  type="button"
                  onClick={onCancel}
                  className="px-4 py-2 border border-border-card rounded-xl text-text-secondary hover:bg-slate-50 hover:text-text-primary transition-colors text-sm font-medium"
                >
                  {cancelLabel}
                </button>
                <button
                  type="button"
                  onClick={onConfirm}
                  autoFocus
                  className={clsx(
                    "px-4 py-2 rounded-xl text-white transition-colors text-sm font-semibold shadow-sm",
                    variant === "danger"
                      ? "bg-danger hover:bg-red-700"
                      : "bg-primary hover:bg-primary-hover"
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
