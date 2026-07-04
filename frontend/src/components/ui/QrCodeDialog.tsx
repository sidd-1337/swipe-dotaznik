"use client";

import { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { QRCodeCanvas } from "qrcode.react";
import { Copy, Download, X } from "lucide-react";
import { useTranslations } from "next-intl";
import clsx from "clsx";
import type { AdminTheme } from "@/lib/adminTheme";

interface Props {
  open: boolean;
  /** Sdílený odkaz na dotazník; QR je jeho čistou funkcí, nic se neukládá. */
  url: string;
  questionnaireTitle: string;
  theme?: AdminTheme;
  onClose: () => void;
  /** Kopírování deleguje na stránku (sdílí logiku i toast s tlačítkem Kopírovat odkaz). */
  onCopy: () => void;
}

export default function QrCodeDialog({
  open,
  url,
  questionnaireTitle,
  theme = "solid",
  onClose,
  onCopy,
}: Props) {
  const t = useTranslations("admin");
  const night = theme === "night";
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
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
  }, [open, onClose]);

  const handleDownload = () => {
    const canvas = dialogRef.current?.querySelector("canvas");
    if (!canvas) return;
    const a = document.createElement("a");
    a.href = canvas.toDataURL("image/png");
    a.download = `qr-${url.split("/").pop() || "dotaznik"}.png`;
    a.click();
  };

  const secondaryBtn = clsx(
    "flex items-center gap-2 px-4 py-2 border rounded-xl transition-colors text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
    night
      ? "border-white/15 text-zinc-300 hover:bg-white/10 hover:text-zinc-100 focus-visible:ring-amber-400 focus-visible:ring-offset-[#16151f]"
      : "border-border-card text-text-secondary hover:bg-slate-50 hover:text-text-primary focus-visible:ring-amber-500 focus-visible:ring-offset-white"
  );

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
            onClick={onClose}
            aria-hidden="true"
          />
          <motion.div
            ref={dialogRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="qr-dialog-title"
            className={clsx(
              "relative rounded-2xl shadow-2xl w-full max-w-sm border",
              night ? "bg-[#16151f] border-white/10" : "bg-white border-border-card"
            )}
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
          >
            <button
              type="button"
              onClick={onClose}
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
              <h2
                id="qr-dialog-title"
                className={clsx(
                  "text-lg font-semibold pr-8",
                  night ? "text-zinc-100" : "text-text-primary"
                )}
              >
                {t("qrDialogTitle")}
              </h2>
              <p
                className={clsx(
                  "text-sm mt-1 truncate",
                  night ? "text-zinc-400" : "text-text-secondary"
                )}
              >
                {questionnaireTitle}
              </p>

              {/* QR vždy na bílém podkladu, i v nočním režimu, kvůli čitelnosti skenerem */}
              <div className="mt-4 flex justify-center">
                <div className="bg-white rounded-xl p-4 border border-slate-200">
                  <QRCodeCanvas value={url} size={224} marginSize={1} />
                </div>
              </div>

              <p
                className={clsx(
                  "text-xs mt-3 text-center break-all",
                  night ? "text-zinc-500" : "text-text-secondary"
                )}
              >
                {url}
              </p>

              <div className="flex justify-center gap-3 mt-5">
                <button type="button" onClick={onCopy} className={secondaryBtn}>
                  <Copy className="w-4 h-4" />
                  {t("copyLink")}
                </button>
                <button type="button" onClick={handleDownload} autoFocus className={secondaryBtn}>
                  <Download className="w-4 h-4" />
                  {t("qrDownload")}
                </button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
