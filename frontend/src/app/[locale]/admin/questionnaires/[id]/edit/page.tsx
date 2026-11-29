"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { Questionnaire } from "@/types";
import { ArrowLeft, AlertTriangle } from "lucide-react";
import { useAdminTheme } from "@/lib/adminTheme";
import CutPointFields, { parseCutPoints, parseLabels } from "@/components/admin/CutPointFields";
import InfoTooltip from "@/components/ui/InfoTooltip";
import { CardSkeleton } from "@/components/ui/Skeleton";

export default function EditQuestionnairePage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const questionnaireId = params.id as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [original, setOriginal] = useState<Questionnaire | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [isAdaptive, setIsAdaptive] = useState(true);
  const [isActive, setIsActive] = useState(true);
  const [maxQuestions, setMaxQuestions] = useState<number | "">("");
  const [seThreshold, setSeThreshold] = useState<number | "">(0.32);
  const [allowDk, setAllowDk] = useState(true);
  const [dkScoring, setDkScoring] = useState<"credit" | "missing">("credit");
  const [enableClass, setEnableClass] = useState(false);
  const [cutPointsStr, setCutPointsStr] = useState("");
  const [labelsStr, setLabelsStr] = useState("");
  const [ciMult, setCiMult] = useState<number | "">(1.65);
  const [confirmed, setConfirmed] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fieldClass = night
    ? "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none [color-scheme:dark]"
    : "border border-border-card bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none";
  const focusRing = clsx(
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
    night
      ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
      : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const q = await api.get<Questionnaire>(`/questionnaires/${questionnaireId}`);
        if (cancelled) return;
        setOriginal(q);
        setTitle(q.title);
        setDescription(q.description ?? "");
        setIsAdaptive(q.is_adaptive);
        setIsActive(q.is_active);
        setMaxQuestions(q.max_questions ?? "");
        setSeThreshold(q.se_stop_threshold ?? "");
        setAllowDk(q.allow_dk);
        setDkScoring(q.dk_scoring ?? "credit");
        const hasCuts = !!(q.cut_points && q.cut_points.length);
        setEnableClass(hasCuts);
        setCutPointsStr(q.cut_points?.join(", ") ?? "");
        setLabelsStr(q.category_labels?.join(", ") ?? "");
        setCiMult(q.ci_multiplier ?? 1.65);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Nepodařilo se načíst dotazník.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [questionnaireId]);

  // Pole, která půjdou uložit. Cut-pointy se posílají jen u adaptivního režimu;
  // vypnutí klasifikace (nebo přepnutí na sekvenční) je vyčistí na null.
  const useClass = isAdaptive && enableClass;
  const nextCutPoints = useClass ? parseCutPoints(cutPointsStr) : null;
  const nextLabels = useClass ? parseLabels(labelsStr) : null;
  const nextMaxQuestions = maxQuestions === "" ? null : maxQuestions;
  // Práh přesnosti se mění jen v adaptivním režimu; jinak zůstává původní hodnota.
  const nextSeThreshold = isAdaptive
    ? (seThreshold === "" ? null : seThreshold)
    : (original?.se_stop_threshold ?? null);

  // Citlivá změna = ovlivní srovnatelnost už sebraných dat (délka, režim, cut-pointy).
  const hasResponses = (original?.session_count ?? 0) > 0;
  const sensitiveChanged =
    !!original &&
    (isAdaptive !== original.is_adaptive ||
      nextMaxQuestions !== original.max_questions ||
      nextSeThreshold !== (original.se_stop_threshold ?? null) ||
      allowDk !== original.allow_dk ||
      JSON.stringify(nextCutPoints) !== JSON.stringify(original.cut_points ?? null) ||
      JSON.stringify(nextLabels) !== JSON.stringify(original.category_labels ?? null));
  const needsConfirm = hasResponses && sensitiveChanged;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (needsConfirm && !confirmed) return;
    setSaving(true);
    setError(null);
    try {
      await api.patch<Questionnaire>(`/questionnaires/${questionnaireId}`, {
        title,
        description: description || null,
        is_active: isActive,
        is_adaptive: isAdaptive,
        max_questions: nextMaxQuestions,
        se_stop_threshold: nextSeThreshold,
        allow_dk: allowDk,
        dk_scoring: allowDk ? dkScoring : "credit",
        cut_points: nextCutPoints,
        category_labels: nextLabels,
        ci_multiplier: useClass && ciMult ? ciMult : 1.65,
      });
      toast.success("Dotazník uložen");
      router.push(`/${locale}/admin/questionnaires`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Uložení se nezdařilo.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className={clsx("h-7 w-64 rounded-md animate-pulse mb-8", night ? "bg-white/10" : "bg-slate-200/80")} />
        <CardSkeleton theme={theme} />
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto">
      <button
        type="button"
        onClick={() => router.push(`/${locale}/admin/questionnaires`)}
        className={clsx("flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors rounded", focusRing)}
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <h1 className="text-2xl font-bold text-text-primary mb-6">{t("editQuestionnaire")}</h1>

      {error && (
        <div
          className={clsx(
            "mb-4 p-3 rounded-xl border text-sm",
            night ? "bg-red-500/10 border-red-500/30 text-red-300" : "bg-red-50 border-red-200 text-danger"
          )}
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-surface rounded-2xl border border-border-card shadow-card p-8 space-y-6">
        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">{t("questionnaireName")} *</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className={clsx("w-full px-4 py-3 rounded-xl", fieldClass)}
            required
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">{t("questionnaireDesc")}</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={3}
            className={clsx("w-full px-4 py-3 rounded-xl resize-none", fieldClass)}
          />
        </div>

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
              className={clsx("text-primary focus:ring-primary", night ? "[color-scheme:dark]" : "")}
            />
            <span className="text-sm text-text-primary">{t("adaptive")} (IRT)</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="radio"
              checked={!isAdaptive}
              onChange={() => setIsAdaptive(false)}
              className={clsx("text-primary focus:ring-primary", night ? "[color-scheme:dark]" : "")}
            />
            <span className="text-sm text-text-primary">{t("sequential")}</span>
          </label>
        </div>

        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">{t("maxQuestions")} (volitelné)</label>
          <input
            type="number"
            value={maxQuestions}
            onChange={(e) => setMaxQuestions(e.target.value ? parseInt(e.target.value) : "")}
            min={1}
            className={clsx("w-32 px-4 py-3 rounded-xl", fieldClass)}
            placeholder={t("noLimit")}
          />
          <p className="text-xs text-text-secondary mt-1">
            {t("currentLabel", { value: original?.max_questions ?? t("noLimit") })}
            {" · "}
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
              onChange={(e) => setSeThreshold(e.target.value ? parseFloat(e.target.value) : "")}
              step="any"
              min={0.01}
              max={1}
              className={clsx("w-32 px-4 py-3 rounded-xl", fieldClass)}
              placeholder={t("noLimit")}
            />
            <p className="text-xs text-text-secondary mt-1">
              {t("currentLabel", {
                value:
                  original?.se_stop_threshold != null
                    ? original.se_stop_threshold.toLocaleString(locale)
                    : t("noLimit"),
              })}
            </p>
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

        <label className="flex items-center gap-2 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className={clsx("w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark]" : "")}
          />
          <span className="text-sm text-text-primary">{tc("active")}</span>
        </label>

        {needsConfirm && (
          <div
            className={clsx(
              "rounded-xl border p-4",
              night ? "bg-amber-400/10 border-amber-400/30" : "bg-amber-50 border-amber-200"
            )}
          >
            <div className="flex items-start gap-2">
              <AlertTriangle className={clsx("w-5 h-5 shrink-0 mt-0.5", night ? "text-amber-300" : "text-amber-600")} />
              <div>
                <p className={clsx("text-sm font-semibold", night ? "text-amber-200" : "text-amber-900")}>
                  {t("changeWarningTitle", { count: original?.session_count ?? 0 })}
                </p>
                <p className={clsx("text-sm mt-1", night ? "text-amber-300/80" : "text-amber-800")}>
                  {t("changeWarning")}
                </p>
                <label className="flex items-center gap-2 cursor-pointer select-none mt-3">
                  <input
                    type="checkbox"
                    checked={confirmed}
                    onChange={(e) => setConfirmed(e.target.checked)}
                    className={clsx("w-4 h-4 rounded text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark]" : "")}
                  />
                  <span className={clsx("text-sm font-medium", night ? "text-amber-200" : "text-amber-900")}>
                    {t("changeConfirm")}
                  </span>
                </label>
              </div>
            </div>
          </div>
        )}

        <div className="flex justify-end gap-3 pt-4">
          <button
            type="button"
            onClick={() => router.push(`/${locale}/admin/questionnaires`)}
            className={clsx(
              "px-6 py-3 rounded-xl border transition-colors",
              focusRing,
              night ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20" : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50"
            )}
          >
            {tc("cancel")}
          </button>
          <button
            type="submit"
            disabled={saving || !title || (needsConfirm && !confirmed)}
            className={clsx(
              "px-6 py-3 btn-warm text-white font-semibold rounded-xl transition-shadow shadow-card hover:shadow-card-hover disabled:opacity-50",
              focusRing
            )}
          >
            {tc("save")}
          </button>
        </div>
      </form>
    </div>
  );
}
