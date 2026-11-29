"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import type { Question, Questionnaire } from "@/types";
import {
  Plus,
  Trash2,
  GripVertical,
  ChevronDown,
  ChevronUp,
  Settings,
  BarChart3,
  X,
} from "lucide-react";
import clsx from "clsx";
import PageTransition from "@/components/ui/PageTransition";
import Breadcrumbs from "@/components/ui/Breadcrumbs";
import IconButton from "@/components/ui/IconButton";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { useAdminTheme } from "@/lib/adminTheme";
import InfoTooltip from "@/components/ui/InfoTooltip";
import AliasInput from "@/components/ui/AliasInput";

export default function QuestionsPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedIrt, setExpandedIrt] = useState<string | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [deleteTarget, setDeleteTarget] = useState<Question | null>(null);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  // Otázky, jejichž smazání backend odmítl 409 (mají nasbírané odpovědi);
  // maže se až po druhém, explicitním potvrzení přes ?force=true.
  const [forceDeleteIds, setForceDeleteIds] = useState<string[]>([]);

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

  useEffect(() => {
    loadData();
  }, [questionnaireId]);

  const loadData = async () => {
    try {
      const [q, qs] = await Promise.all([
        api.get<Questionnaire>(`/questionnaires/${questionnaireId}`),
        api.get<Question[]>(`/questionnaires/${questionnaireId}/questions`),
      ]);
      setQuestionnaire(q);
      setQuestions(qs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se načíst otázky.");
    } finally {
      setLoading(false);
    }
  };

  const addQuestion = async () => {
    try {
      const q = await api.post<Question>(
        `/questionnaires/${questionnaireId}/questions`,
        { text: "Nová otázka", order_index: 0 }
      );
      setQuestions((prev) => [...prev, q]);
      toast.success("Otázka přidána");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Nepodařilo se přidat otázku.");
    }
  };

  const updateQuestion = async (id: string, data: Partial<Question>) => {
    try {
      const updated = await api.patch<Question>(`/questions/${id}`, data);
      setQuestions((prev) => prev.map((q) => (q.id === id ? updated : q)));
    } catch {
      // Tiché selhání při auto-save
    }
  };

  // Alias se ukládá až po opuštění pole; chybu (např. 409) předává komponentě,
  // která ji zobrazí pod polem, proto zde výjimku nezachytáváme.
  const saveAlias = async (id: string, alias: string | null) => {
    const updated = await api.patch<Question>(`/questions/${id}`, { alias });
    setQuestions((prev) => prev.map((q) => (q.id === id ? updated : q)));
  };

  const removeFromState = (ids: string[]) => {
    setQuestions((prev) => prev.filter((q) => !ids.includes(q.id)));
    setSelected((prev) => {
      const next = new Set(prev);
      ids.forEach((id) => next.delete(id));
      return next;
    });
  };

  const confirmDeleteSingle = async () => {
    if (!deleteTarget) return;
    const id = deleteTarget.id;
    setDeleteTarget(null);
    try {
      await api.delete(`/questions/${id}`);
      removeFromState([id]);
      toast.success("Otázka smazána");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setForceDeleteIds([id]);
        return;
      }
      toast.error(err instanceof Error ? err.message : "Smazání otázky se nezdařilo.");
    }
  };

  const confirmDeleteBulk = async () => {
    const ids = Array.from(selected);
    setBulkDeleteOpen(false);
    const results = await Promise.all(
      ids.map(async (id) => {
        try {
          await api.delete(`/questions/${id}`);
          return { id, status: "deleted" as const };
        } catch (err) {
          return {
            id,
            status:
              err instanceof ApiError && err.status === 409
                ? ("conflict" as const)
                : ("failed" as const),
          };
        }
      })
    );
    const deleted = results.filter((r) => r.status === "deleted").map((r) => r.id);
    const conflicts = results.filter((r) => r.status === "conflict").map((r) => r.id);
    const failed = results.filter((r) => r.status === "failed").length;
    if (deleted.length > 0) {
      removeFromState(deleted);
      toast.success(`Smazáno ${deleted.length} otázek`);
    }
    if (failed > 0) toast.error("Některé otázky se nepodařilo smazat.");
    if (conflicts.length > 0) setForceDeleteIds(conflicts);
  };

  const confirmForceDelete = async () => {
    const ids = forceDeleteIds;
    setForceDeleteIds([]);
    try {
      await Promise.all(ids.map((id) => api.delete(`/questions/${id}?force=true`)));
      removeFromState(ids);
      toast.success(ids.length === 1 ? "Otázka smazána" : `Smazáno ${ids.length} otázek`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Smazání otázky se nezdařilo.");
    }
  };

  const toggleSelect = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selected.size === questions.length) {
      setSelected(new Set());
    } else {
      setSelected(new Set(questions.map((q) => q.id)));
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className={clsx("h-4 w-64 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className={clsx("h-7 w-80 rounded-md animate-pulse mb-8", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className="space-y-4">
          <CardSkeleton theme={theme} />
          <CardSkeleton theme={theme} />
          <CardSkeleton theme={theme} />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <p className={clsx("mb-3", night ? "text-red-300" : "text-danger")}>{error}</p>
          <button
            type="button"
            onClick={() => { setError(null); setLoading(true); loadData(); }}
            className={clsx("px-4 py-2 btn-warm text-white rounded-lg text-sm font-semibold", focusRing)}
          >
            Zkusit znovu
          </button>
        </div>
      </div>
    );
  }

  const allSelected = questions.length > 0 && selected.size === questions.length;

  const showScoreUnknown = !!questionnaire && questionnaire.allow_dk && questionnaire.dk_scoring === "credit";
  return (
    <PageTransition>
      <div className="max-w-4xl mx-auto pb-28">
        <Breadcrumbs
          items={[
            { label: t("questionnaires"), href: `/${locale}/admin/questionnaires` },
            { label: questionnaire?.title ?? "…", href: `/${locale}/admin/questionnaires/${questionnaireId}/questions` },
            { label: t("questions") },
          ]}
        />

        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-text-primary">
              {questionnaire?.title}
            </h1>
            <p className="text-text-secondary mt-1">
              {t("questions")} ({questions.length})
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() =>
                router.push(`/${locale}/admin/questionnaires/${questionnaireId}/form-fields`)
              }
              className={clsx(
                "flex items-center gap-2 px-4 py-2 rounded-xl border transition-colors",
                focusRing,
                night
                  ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20"
                  : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50"
              )}
            >
              <Settings className="w-4 h-4" />
              {t("respondentForm")}
            </button>
            <button
              type="button"
              onClick={() =>
                router.push(`/${locale}/admin/questionnaires/${questionnaireId}/results`)
              }
              className={clsx(
                "flex items-center gap-2 px-4 py-2 btn-warm text-white font-semibold rounded-xl shadow-card hover:shadow-card-hover transition-shadow",
                focusRing
              )}
            >
              <BarChart3 className="w-4 h-4" />
              {t("results")}
            </button>
          </div>
        </div>

        {/* Hromadné akce */}
        {questions.length > 0 && (
          <div className="flex items-center justify-between mb-4 px-4 py-3 bg-surface rounded-xl border border-border-card shadow-card">
            <label className="flex items-center gap-3 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={toggleSelectAll}
                className={clsx("w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark] focus:ring-offset-[#16151f]" : "focus:ring-offset-white")}
              />
              <span className="text-sm text-text-secondary">
                {selected.size > 0
                  ? `Vybráno ${selected.size} z ${questions.length}`
                  : "Vybrat vše"}
              </span>
            </label>
            {selected.size > 0 && (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelected(new Set())}
                  className={clsx(
                    "flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg transition-colors",
                    night
                      ? "text-zinc-300 hover:bg-white/10 hover:text-zinc-100"
                      : "text-text-secondary hover:bg-slate-100 hover:text-text-primary"
                  )}
                >
                  <X className="w-4 h-4" />
                  Zrušit výběr
                </button>
                <button
                  type="button"
                  onClick={() => setBulkDeleteOpen(true)}
                  className={clsx(
                    "flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium bg-danger text-white hover:bg-red-700 rounded-lg transition-colors shadow-sm",
                    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500 focus-visible:ring-offset-2",
                    night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]"
                  )}
                >
                  <Trash2 className="w-4 h-4" />
                  Smazat ({selected.size})
                </button>
              </div>
            )}
          </div>
        )}

        {/* Otázky */}
        <div className="space-y-4">
          {questions.map((q, idx) => {
            const isSelected = selected.has(q.id);
            return (
            <div
              key={q.id}
              className={clsx(
                "bg-surface rounded-xl border shadow-card hover:shadow-card-hover p-6 transition-all",
                isSelected
                  ? "border-primary/60 ring-2 ring-primary/20"
                  : "border-border-card"
              )}
            >
              <div className="flex items-start gap-4">
                <div className="flex items-center gap-2 pt-2">
                  <input
                    type="checkbox"
                    checked={isSelected}
                    onChange={() => toggleSelect(q.id)}
                    aria-label={`Vybrat otázku #${idx + 1}`}
                    className={clsx("w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary", night ? "[color-scheme:dark] focus:ring-offset-[#16151f]" : "focus:ring-offset-white")}
                  />
                  <GripVertical className="w-4 h-4 text-text-secondary" />
                  <span className="text-sm font-medium text-text-secondary">#{idx + 1}</span>
                </div>

                <div className="flex-1 space-y-4">
                  <textarea
                    value={q.text}
                    onChange={(e) =>
                      updateQuestion(q.id, { text: e.target.value })
                    }
                    rows={2}
                    className={clsx("w-full px-4 py-3 rounded-xl resize-none", fieldClass)}
                    placeholder={t("questionText")}
                  />

                  <div className="sm:w-1/2">
                    <AliasInput
                      label={t("alias")}
                      tooltip={t("tooltips.alias")}
                      placeholder={`q${q.order_index}`}
                      invalidMessage={t("aliasInvalid")}
                      reservedMessage={t("aliasReserved")}
                      conflictMessage={t("aliasConflict")}
                      value={q.alias}
                      fieldClass={fieldClass}
                      night={night}
                      onSave={(alias) => saveAlias(q.id, alias)}
                    />
                  </div>

                  <div className={clsx("grid grid-cols-1 gap-3", showScoreUnknown ? "sm:grid-cols-3" : "sm:grid-cols-2")}>
                    <div>
                      <label className="flex items-center text-xs text-text-secondary mb-1">
                        {t("scoreYes")}
                        <InfoTooltip text={t("tooltips.scoreYes")} size={12} />
                      </label>
                      <input
                        type="number"
                        value={q.score_yes}
                        onChange={(e) =>
                          updateQuestion(q.id, {
                            score_yes: parseFloat(e.target.value) || 0,
                          })
                        }
                        step="0.1"
                        className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                      />
                    </div>
                    <div>
                      <label className="flex items-center text-xs text-text-secondary mb-1">
                        {t("scoreNo")}
                        <InfoTooltip text={t("tooltips.scoreNo")} size={12} />
                      </label>
                      <input
                        type="number"
                        value={q.score_no}
                        onChange={(e) =>
                          updateQuestion(q.id, {
                            score_no: parseFloat(e.target.value) || 0,
                          })
                        }
                        step="0.1"
                        className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                      />
                    </div>
                    {showScoreUnknown && (
                      <div>
                        <label className="flex items-center text-xs text-text-secondary mb-1">
                          {t("scoreUnknown")}
                          <InfoTooltip text={t("tooltips.scoreUnknown")} size={12} />
                        </label>
                        <input
                          type="number"
                          value={q.score_unknown}
                          onChange={(e) =>
                            updateQuestion(q.id, {
                              score_unknown: parseFloat(e.target.value) || 0,
                            })
                          }
                          step="0.1"
                          className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                        />
                      </div>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() =>
                      setExpandedIrt(expandedIrt === q.id ? null : q.id)
                    }
                    className={clsx(
                      "flex items-center gap-2 text-sm text-text-secondary hover:text-text-primary transition-colors rounded",
                      focusRing
                    )}
                  >
                    {expandedIrt === q.id ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                    {t("irtParams")}
                  </button>

                  {expandedIrt === q.id && (
                    <div className={clsx("space-y-3 p-4 rounded-xl", night ? "bg-white/5" : "bg-slate-50")}>
                      <div>
                        <label className="flex items-center text-xs text-text-secondary mb-1">
                          {t("irtModel")}
                          <InfoTooltip text={t("tooltips.irtModel")} size={12} />
                        </label>
                        <select
                          value={q.irt_model}
                          onChange={(e) =>
                            updateQuestion(q.id, {
                              irt_model: e.target.value as Question["irt_model"],
                            })
                          }
                          className={clsx("w-full sm:w-44 px-3 py-2 rounded-lg text-sm", fieldClass)}
                        >
                          <option value="1PL">{t("irtModel1pl")}</option>
                          <option value="2PL">2PL: {t("discrimination")} + {t("difficulty")}</option>
                          <option value="3PL">{t("irtModel3pl")}</option>
                        </select>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                        {q.irt_model !== "1PL" && (
                          <div>
                            <label className="flex items-center text-xs text-text-secondary mb-1">
                              {t("discrimination")}
                              <InfoTooltip text={t("tooltips.discrimination")} size={12} />
                            </label>
                            <input
                              type="number"
                              value={q.irt_discrimination}
                              onChange={(e) =>
                                updateQuestion(q.id, {
                                  irt_discrimination:
                                    parseFloat(e.target.value) || 1.0,
                                })
                              }
                              step="0.1"
                              className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                            />
                          </div>
                        )}
                        <div>
                          <label className="flex items-center text-xs text-text-secondary mb-1">
                            {t("difficulty")}
                            <InfoTooltip text={t("tooltips.difficulty")} size={12} />
                          </label>
                          <input
                            type="number"
                            value={q.irt_difficulty}
                            onChange={(e) =>
                              updateQuestion(q.id, {
                                irt_difficulty: parseFloat(e.target.value) || 0.0,
                              })
                            }
                            step="0.1"
                            className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                          />
                        </div>
                        {q.irt_model === "3PL" && (
                          <div>
                            <label className="flex items-center text-xs text-text-secondary mb-1">
                              {t("guessing")}
                              <InfoTooltip text={t("tooltips.guessing")} size={12} />
                            </label>
                            <input
                              type="number"
                              value={q.irt_guessing}
                              onChange={(e) =>
                                updateQuestion(q.id, {
                                  irt_guessing: parseFloat(e.target.value) || 0.0,
                                })
                              }
                              step="0.01"
                              min="0"
                              max="1"
                              className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                            />
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>

                <IconButton
                  icon={Trash2}
                  label={tc("delete")}
                  variant="danger"
                  theme={theme}
                  onClick={() => setDeleteTarget(q)}
                />
              </div>
            </div>
          );
          })}

          <button
            type="button"
            onClick={addQuestion}
            className={clsx(
              "w-full py-4 border-2 border-dashed border-border-card rounded-xl text-text-secondary hover:border-primary hover:text-primary transition-colors flex items-center justify-center gap-2",
              focusRing
            )}
          >
            <Plus className="w-5 h-5" />
            {t("addQuestion")}
          </button>
        </div>
      </div>

      <ConfirmDialog
        open={!!deleteTarget}
        theme={theme}
        title="Smazat otázku"
        message={
          deleteTarget
            ? `Opravdu chcete smazat tuto otázku?\n\n„${deleteTarget.text}"\n\nTuto akci nelze vrátit zpět.`
            : ""
        }
        confirmLabel="Smazat"
        variant="danger"
        onConfirm={confirmDeleteSingle}
        onCancel={() => setDeleteTarget(null)}
      />

      <ConfirmDialog
        open={bulkDeleteOpen}
        theme={theme}
        title={`Smazat ${selected.size} otázek`}
        message={`Opravdu chcete smazat ${selected.size} vybraných otázek? Tuto akci nelze vrátit zpět.`}
        confirmLabel={`Smazat ${selected.size}`}
        variant="danger"
        onConfirm={confirmDeleteBulk}
        onCancel={() => setBulkDeleteOpen(false)}
      />

      <ConfirmDialog
        open={forceDeleteIds.length > 0}
        theme={theme}
        title="Otázka má nasbírané odpovědi"
        message={
          forceDeleteIds.length === 1
            ? "Tato otázka už má nasbírané odpovědi respondentů. Smazáním otázky nenávratně smažete i všechny tyto odpovědi a změní se spočítané výsledky. Opravdu pokračovat?"
            : `${forceDeleteIds.length} vybraných otázek už má nasbírané odpovědi respondentů. Smazáním nenávratně smažete i všechny tyto odpovědi a změní se spočítané výsledky. Opravdu pokračovat?`
        }
        confirmLabel="Smazat včetně odpovědí"
        variant="danger"
        onConfirm={confirmForceDelete}
        onCancel={() => setForceDeleteIds([])}
      />
    </PageTransition>
  );
}
