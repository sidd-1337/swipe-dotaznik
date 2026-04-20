"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { api } from "@/lib/api";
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

export default function QuestionsPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;

  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedIrt, setExpandedIrt] = useState<string | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [deleteTarget, setDeleteTarget] = useState<Question | null>(null);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);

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

  const confirmDeleteSingle = async () => {
    if (!deleteTarget) return;
    const id = deleteTarget.id;
    setDeleteTarget(null);
    try {
      await api.delete(`/questions/${id}`);
      setQuestions((prev) => prev.filter((q) => q.id !== id));
      setSelected((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
      toast.success("Otázka smazána");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Smazání otázky se nezdařilo.");
    }
  };

  const confirmDeleteBulk = async () => {
    const ids = Array.from(selected);
    setBulkDeleteOpen(false);
    try {
      await Promise.all(ids.map((id) => api.delete(`/questions/${id}`)));
      setQuestions((prev) => prev.filter((q) => !selected.has(q.id)));
      setSelected(new Set());
      toast.success(`Smazáno ${ids.length} otázek`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Hromadné smazání se nezdařilo.");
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
        <div className="h-4 w-64 rounded-md bg-slate-200/80 animate-pulse mb-6" />
        <div className="h-7 w-80 rounded-md bg-slate-200/80 animate-pulse mb-8" />
        <div className="space-y-4">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <p className="text-danger mb-3">{error}</p>
          <button
            onClick={() => { setError(null); setLoading(true); loadData(); }}
            className="px-4 py-2 bg-primary text-white rounded-lg text-sm"
          >
            Zkusit znovu
          </button>
        </div>
      </div>
    );
  }

  const allSelected = questions.length > 0 && selected.size === questions.length;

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

        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-text-primary">
              {questionnaire?.title}
            </h1>
            <p className="text-text-secondary mt-1">
              {t("questions")} ({questions.length})
            </p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={() =>
                router.push(`/${locale}/admin/questionnaires/${questionnaireId}/form-fields`)
              }
              className="flex items-center gap-2 px-4 py-2 border border-border-card rounded-xl text-text-secondary hover:bg-slate-100 hover:text-text-primary transition-colors"
            >
              <Settings className="w-4 h-4" />
              {t("respondentForm")}
            </button>
            <button
              onClick={() =>
                router.push(`/${locale}/admin/questionnaires/${questionnaireId}/results`)
              }
              className="flex items-center gap-2 px-4 py-2 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors shadow-card hover:shadow-card-hover"
            >
              <BarChart3 className="w-4 h-4" />
              {t("results")}
            </button>
          </div>
        </div>

        {/* Bulk action bar */}
        {questions.length > 0 && (
          <div className="flex items-center justify-between mb-4 px-4 py-3 bg-white rounded-xl border border-border-card shadow-sm">
            <label className="flex items-center gap-3 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={toggleSelectAll}
                className="w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary"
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
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-text-secondary hover:bg-slate-100 hover:text-text-primary rounded-lg transition-colors"
                >
                  <X className="w-4 h-4" />
                  Zrušit výběr
                </button>
                <button
                  type="button"
                  onClick={() => setBulkDeleteOpen(true)}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium bg-danger text-white hover:bg-red-700 rounded-lg transition-colors shadow-sm"
                >
                  <Trash2 className="w-4 h-4" />
                  Smazat ({selected.size})
                </button>
              </div>
            )}
          </div>
        )}

        {/* Questions */}
        <div className="space-y-4">
          {questions.map((q, idx) => {
            const isSelected = selected.has(q.id);
            return (
            <div
              key={q.id}
              className={clsx(
                "bg-white rounded-xl border shadow-card hover:shadow-card-hover p-6 transition-all",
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
                    aria-label="Vybrat otázku"
                    className="w-4 h-4 rounded border-border-card text-primary focus:ring-2 focus:ring-primary"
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
                    className="w-full px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                    placeholder={t("questionText")}
                  />

                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className="block text-xs text-text-secondary mb-1">
                        {t("scoreYes")}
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
                        className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-text-secondary mb-1">
                        {t("scoreNo")}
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
                        className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-text-secondary mb-1">
                        {t("scoreUnknown")}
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
                        className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                      />
                    </div>
                  </div>

                  <button
                    onClick={() =>
                      setExpandedIrt(expandedIrt === q.id ? null : q.id)
                    }
                    className="flex items-center gap-2 text-sm text-text-secondary hover:text-text-primary transition-colors"
                  >
                    {expandedIrt === q.id ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                    {t("irtParams")}
                  </button>

                  {expandedIrt === q.id && (
                    <div className="grid grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl">
                      <div>
                        <label className="block text-xs text-text-secondary mb-1">
                          {t("discrimination")}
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
                          className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-text-secondary mb-1">
                          {t("difficulty")}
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
                          className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-text-secondary mb-1">
                          {t("guessing")}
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
                          className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                        />
                      </div>
                    </div>
                  )}
                </div>

                <IconButton
                  icon={Trash2}
                  label={tc("delete")}
                  variant="danger"
                  onClick={() => setDeleteTarget(q)}
                />
              </div>
            </div>
          );
          })}

          <button
            onClick={addQuestion}
            className="w-full py-4 border-2 border-dashed border-border-card rounded-xl text-text-secondary hover:border-primary hover:text-primary transition-colors flex items-center justify-center gap-2"
          >
            <Plus className="w-5 h-5" />
            {t("addQuestion")}
          </button>
        </div>
      </div>

      <ConfirmDialog
        open={!!deleteTarget}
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
        title={`Smazat ${selected.size} otázek`}
        message={`Opravdu chcete smazat ${selected.size} vybraných otázek? Tuto akci nelze vrátit zpět.`}
        confirmLabel={`Smazat ${selected.size}`}
        variant="danger"
        onConfirm={confirmDeleteBulk}
        onCancel={() => setBulkDeleteOpen(false)}
      />
    </PageTransition>
  );
}
