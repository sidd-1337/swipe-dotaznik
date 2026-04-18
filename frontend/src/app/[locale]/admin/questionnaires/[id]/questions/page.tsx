"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Question, Questionnaire } from "@/types";
import {
  ArrowLeft,
  Plus,
  Trash2,
  GripVertical,
  ChevronDown,
  ChevronUp,
  Settings,
} from "lucide-react";

export default function QuestionsPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;

  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedIrt, setExpandedIrt] = useState<string | null>(null);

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
    } catch (err) {
      alert(err instanceof Error ? err.message : "Nepodařilo se přidat otázku.");
    }
  };

  const updateQuestion = async (id: string, data: Partial<Question>) => {
    try {
      const updated = await api.patch<Question>(`/questions/${id}`, data);
      setQuestions((prev) => prev.map((q) => (q.id === id ? updated : q)));
    } catch {
      // Tiché selhání při auto-save — server může mít stale data, ale UI zůstane
    }
  };

  const deleteQuestion = async (id: string) => {
    try {
      await api.delete(`/questions/${id}`);
      setQuestions((prev) => prev.filter((q) => q.id !== id));
    } catch (err) {
      alert(err instanceof Error ? err.message : "Smazání otázky se nezdařilo.");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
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

  return (
    <div className="max-w-4xl mx-auto">
      <button
        onClick={() => router.push("/cs/admin/questionnaires")}
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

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
              router.push(`/cs/admin/questionnaires/${questionnaireId}/form-fields`)
            }
            className="flex items-center gap-2 px-4 py-2 border border-gray-200 rounded-xl text-text-secondary hover:bg-gray-50 transition-colors"
          >
            <Settings className="w-4 h-4" />
            {t("respondentForm")}
          </button>
          <button
            onClick={() =>
              router.push(`/cs/admin/questionnaires/${questionnaireId}/results`)
            }
            className="flex items-center gap-2 px-4 py-2 border border-gray-200 rounded-xl text-text-secondary hover:bg-gray-50 transition-colors"
          >
            {t("results")}
          </button>
        </div>
      </div>

      {/* Questions */}
      <div className="space-y-4">
        {questions.map((q, idx) => (
          <div
            key={q.id}
            className="bg-white rounded-xl border border-gray-100 p-6"
          >
            <div className="flex items-start gap-4">
              <div className="flex items-center gap-2 text-text-secondary pt-2">
                <GripVertical className="w-4 h-4" />
                <span className="text-sm font-medium">#{idx + 1}</span>
              </div>

              <div className="flex-1 space-y-4">
                {/* Question text */}
                <textarea
                  value={q.text}
                  onChange={(e) =>
                    updateQuestion(q.id, { text: e.target.value })
                  }
                  rows={2}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                  placeholder={t("questionText")}
                />

                {/* Score row */}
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
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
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
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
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
                      className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                    />
                  </div>
                </div>

                {/* IRT toggle */}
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
                  <div className="grid grid-cols-3 gap-3 bg-gray-50 p-4 rounded-xl">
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
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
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
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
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
                        className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                      />
                    </div>
                  </div>
                )}
              </div>

              <button
                onClick={() => deleteQuestion(q.id)}
                className="p-2 rounded-lg hover:bg-red-50 text-danger transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}

        {/* Add question button */}
        <button
          onClick={addQuestion}
          className="w-full py-6 border-2 border-dashed border-gray-200 rounded-xl text-text-secondary hover:border-primary hover:text-primary transition-colors flex items-center justify-center gap-2"
        >
          <Plus className="w-5 h-5" />
          {t("addQuestion")}
        </button>
      </div>
    </div>
  );
}
