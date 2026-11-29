"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { Questionnaire } from "@/types";
import { ArrowLeft } from "lucide-react";
import { useAdminTheme } from "@/lib/adminTheme";
import CutPointFields, { parseCutPoints, parseLabels } from "@/components/admin/CutPointFields";
import InfoTooltip from "@/components/ui/InfoTooltip";

export default function NewQuestionnairePage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [isAdaptive, setIsAdaptive] = useState(true);
  const [maxQuestions, setMaxQuestions] = useState<number | "">("");
  const [seThreshold, setSeThreshold] = useState<number | "">(0.32);
  const [allowDk, setAllowDk] = useState(true);
  const [dkScoring, setDkScoring] = useState<"credit" | "missing">("credit");
  const [enableClass, setEnableClass] = useState(false);
  const [cutPointsStr, setCutPointsStr] = useState("");
  const [labelsStr, setLabelsStr] = useState("");
  const [ciMult, setCiMult] = useState<number | "">(1.65);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Vstupní pole musí mít explicitní noční styl, jinak nativní prvky zůstanou
  // bílé a nečitelné. Geometrie (padding, rounded) se přidává u konkrétního pole.
  const fieldClass = night
    ? "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none [color-scheme:dark]"
    : "border border-border-card bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none";
  const focusRing = clsx(
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
    night
      ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
      : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const useClass = isAdaptive && enableClass;
      const q = await api.post<Questionnaire>("/questionnaires", {
        title,
        description: description || null,
        is_adaptive: isAdaptive,
        max_questions: maxQuestions || null,
        // Práh přesnosti platí jen u adaptivního režimu; jinak se vynechá a
        // použije se výchozí hodnota backendu.
        ...(isAdaptive ? { se_stop_threshold: seThreshold === "" ? null : seThreshold } : {}),
        allow_dk: allowDk,
        dk_scoring: allowDk ? dkScoring : "credit",
        cut_points: useClass ? parseCutPoints(cutPointsStr) : null,
        category_labels: useClass ? parseLabels(labelsStr) : null,
        ci_multiplier: useClass && ciMult ? ciMult : 1.65,
      });
      router.push(`/${locale}/admin/questionnaires/${q.id}/questions`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se vytvořit dotazník.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto">
      <button
        type="button"
        onClick={() => router.back()}
        className={clsx(
          "flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors rounded",
          focusRing
        )}
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <h1 className="text-2xl font-bold text-text-primary mb-6">
        {t("newQuestionnaire")}
      </h1>

      {error && (
        <div
          className={clsx(
            "mb-4 p-3 rounded-xl border text-sm",
            night
              ? "bg-red-500/10 border-red-500/30 text-red-300"
              : "bg-red-50 border-red-200 text-danger"
          )}
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-surface rounded-2xl border border-border-card shadow-card p-8 space-y-6">
        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">
            {t("questionnaireName")} *
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className={clsx("w-full px-4 py-3 rounded-xl", fieldClass)}
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">
            {t("questionnaireDesc")}
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={3}
            className={clsx("w-full px-4 py-3 rounded-xl resize-none", fieldClass)}
          />
        </div>

        <div className="flex items-center gap-8">
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center text-sm font-medium text-text-primary">
              {t("mode")}:
              <InfoTooltip text={t("tooltips.mode")} size={13} />
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                checked={isAdaptive}
                onChange={() => setIsAdaptive(true)}
                className={clsx("text-primary focus:ring-primary", night ? "[color-scheme:dark] focus:ring-offset-[#16151f]" : "focus:ring-offset-white")}
              />
              <span className="text-sm text-text-primary">{t("adaptive")} (IRT)</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                checked={!isAdaptive}
                onChange={() => setIsAdaptive(false)}
                className={clsx("text-primary focus:ring-primary", night ? "[color-scheme:dark] focus:ring-offset-[#16151f]" : "focus:ring-offset-white")}
              />
              <span className="text-sm text-text-primary">{t("sequential")}</span>
            </label>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">
            {t("maxQuestions")} (volitelné)
          </label>
          <input
            type="number"
            value={maxQuestions}
            onChange={(e) =>
              setMaxQuestions(e.target.value ? parseInt(e.target.value) : "")
            }
            min={1}
            className={clsx("w-32 px-4 py-3 rounded-xl", fieldClass)}
            placeholder={t("noLimit")}
          />
          <p className="text-xs text-text-secondary mt-1">
            {t("maxQuestionsHint")}{isAdaptive ? ` ${t("maxQuestionsAdaptiveHint")}` : ""}
          </p>
        </div>

        {isAdaptive && (
          <div>
            <label className="flex items-center gap-2 mb-1">
              <span className="text-sm font-medium text-text-primary">{t("seThreshold")}</span>
              <InfoTooltip text={t("tooltips.seThreshold")} size={13} />
            </label>
            <input
              type="number"
              value={seThreshold}
              onChange={(e) =>
                setSeThreshold(e.target.value ? parseFloat(e.target.value) : "")
              }
              step="any"
              min={0.01}
              max={1}
              className={clsx("w-32 px-4 py-3 rounded-xl", fieldClass)}
              placeholder={t("noLimit")}
            />
          </div>
        )}

        <div className="flex items-center">
          <label className="flex items-center gap-2 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={allowDk}
              onChange={(e) => setAllowDk(e.target.checked)}
              className={clsx("w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark]" : "")}
            />
            <span className="text-sm font-medium text-text-primary">{t("allowDk")}</span>
          </label>
          <InfoTooltip text={t("tooltips.allowDk")} size={13} />
        </div>

        {allowDk && (
          <div>
            <label className="flex items-center gap-2 mb-1">
              <span className="text-sm font-medium text-text-primary">{t("dkScoring")}</span>
              <InfoTooltip text={t("tooltips.dkScoring")} size={13} />
            </label>
            <select
              value={dkScoring}
              onChange={(e) => setDkScoring(e.target.value as "credit" | "missing")}
              className={clsx("w-full px-4 py-3 rounded-xl", fieldClass)}
            >
              <option value="credit">{t("dkScoringCredit")}</option>
              <option value="missing">{t("dkScoringMissing")}</option>
            </select>
          </div>
        )}

        {isAdaptive && (
          <CutPointFields
            enabled={enableClass}
            setEnabled={setEnableClass}
            cutPoints={cutPointsStr}
            setCutPoints={setCutPointsStr}
            labels={labelsStr}
            setLabels={setLabelsStr}
            ciMultiplier={ciMult}
            setCiMultiplier={setCiMult}
          />
        )}

        <div className="flex justify-end gap-3 pt-4">
          <button
            type="button"
            onClick={() => router.back()}
            className={clsx(
              "px-6 py-3 rounded-xl border transition-colors",
              focusRing,
              night
                ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20"
                : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50"
            )}
          >
            {tc("cancel")}
          </button>
          <button
            type="submit"
            disabled={loading || !title}
            className={clsx(
              "px-6 py-3 btn-warm text-white font-semibold rounded-xl transition-shadow shadow-card hover:shadow-card-hover disabled:opacity-50",
              focusRing
            )}
          >
            {tc("create")}
          </button>
        </div>
      </form>
    </div>
  );
}
