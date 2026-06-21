"use client";

import { useTranslations } from "next-intl";
import clsx from "clsx";
import { useAdminTheme } from "@/lib/adminTheme";
import InfoTooltip from "@/components/ui/InfoTooltip";

// Sdílené pole "Klasifikace / screening" pro nový i editační formulář dotazníku.
// Drží jen řetězce; parsování na pole čísel/štítků dělá rodič přes exportované
// helpery (jediný zdroj pravdy, ať se obě obrazovky nerozejdou).

export function parseCutPoints(raw: string): number[] | null {
  const arr = raw
    .split(",")
    .map((x) => parseFloat(x.trim()))
    .filter((x) => !Number.isNaN(x));
  return arr.length ? arr.sort((a, b) => a - b) : null;
}

export function parseLabels(raw: string): string[] | null {
  const arr = raw
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
  return arr.length ? arr : null;
}

export default function CutPointFields({
  enabled,
  setEnabled,
  cutPoints,
  setCutPoints,
  labels,
  setLabels,
  ciMultiplier,
  setCiMultiplier,
}: {
  enabled: boolean;
  setEnabled: (v: boolean) => void;
  cutPoints: string;
  setCutPoints: (v: string) => void;
  labels: string;
  setLabels: (v: string) => void;
  ciMultiplier: number | "";
  setCiMultiplier: (v: number | "") => void;
}) {
  const t = useTranslations("admin");
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const fieldClass = night
    ? "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none [color-scheme:dark]"
    : "border border-border-card bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none";

  return (
    <div className={clsx("rounded-xl border p-4", night ? "border-white/10 bg-white/[0.03]" : "border-border-card bg-slate-50")}>
      <div className="flex items-center">
        <label className="flex items-center gap-2 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(e) => setEnabled(e.target.checked)}
            className={clsx("w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark]" : "")}
          />
          <span className="text-sm font-medium text-text-primary">{t("enableClassification")}</span>
        </label>
        <InfoTooltip text={t("tooltips.enableClassification")} size={13} />
      </div>

      {enabled && (
        <div className="mt-4 space-y-4">
          <div>
            <label className="flex items-center text-xs font-medium text-text-secondary mb-1">{t("cutPoints")}<InfoTooltip text={t("tooltips.cutPoints")} size={12} /></label>
            <input
              type="text"
              value={cutPoints}
              onChange={(e) => setCutPoints(e.target.value)}
              placeholder="0"
              inputMode="decimal"
              className={clsx("w-full sm:w-64 px-3 py-2 rounded-lg text-sm", fieldClass)}
            />
            <p className="text-xs text-text-secondary mt-1">{t("cutPointsHint")}</p>
          </div>
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1">{t("categoryLabels")}</label>
            <input
              type="text"
              value={labels}
              onChange={(e) => setLabels(e.target.value)}
              placeholder="Bez rizika, Riziko"
              className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
            />
            <p className="text-xs text-text-secondary mt-1">{t("categoryLabelsHint")}</p>
          </div>
          <div>
            <label className="flex items-center text-xs font-medium text-text-secondary mb-1">{t("ciMultiplier")}<InfoTooltip text={t("tooltips.ciMultiplier")} size={12} /></label>
            <input
              type="number"
              value={ciMultiplier}
              onChange={(e) => setCiMultiplier(e.target.value ? parseFloat(e.target.value) : "")}
              step="0.05"
              min="0.5"
              className={clsx("w-32 px-3 py-2 rounded-lg text-sm", fieldClass)}
            />
            <p className="text-xs text-text-secondary mt-1">{t("ciMultiplierHint")}</p>
          </div>
        </div>
      )}
    </div>
  );
}
