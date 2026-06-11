"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Questionnaire } from "@/types";
import { ArrowLeft } from "lucide-react";

export default function NewQuestionnairePage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [isAdaptive, setIsAdaptive] = useState(true);
  const [maxQuestions, setMaxQuestions] = useState<number | "">("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const q = await api.post<Questionnaire>("/questionnaires", {
        title,
        description: description || null,
        is_adaptive: isAdaptive,
        max_questions: maxQuestions || null,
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
        onClick={() => router.back()}
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <h1 className="text-2xl font-bold text-text-primary mb-6">
        {t("newQuestionnaire")}
      </h1>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-xl text-danger text-sm">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-border-card shadow-card p-8 space-y-6">
        <div>
          <label className="block text-sm font-medium text-text-primary mb-1">
            {t("questionnaireName")} *
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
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
            className="w-full px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
          />
        </div>

        <div className="flex items-center gap-8">
          <div className="flex items-center gap-3">
            <label className="text-sm font-medium text-text-primary">
              Režim:
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                checked={isAdaptive}
                onChange={() => setIsAdaptive(true)}
                className="text-primary focus:ring-primary"
              />
              <span className="text-sm">{t("adaptive")} (IRT)</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                checked={!isAdaptive}
                onChange={() => setIsAdaptive(false)}
                className="text-primary focus:ring-primary"
              />
              <span className="text-sm">{t("sequential")}</span>
            </label>
          </div>
        </div>

        {isAdaptive && (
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
              className="w-32 px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
              placeholder="Bez limitu"
            />
            <p className="text-xs text-text-secondary mt-1">
              Maximální počet otázek, které respondent dostane (IRT vybere nejrelevantnější)
            </p>
          </div>
        )}

        <div className="flex justify-end gap-3 pt-4">
          <button
            type="button"
            onClick={() => router.back()}
            className="px-6 py-3 border border-border-card rounded-xl text-text-secondary hover:bg-gray-50 transition-colors"
          >
            {tc("cancel")}
          </button>
          <button
            type="submit"
            disabled={loading || !title}
            className="px-6 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors disabled:opacity-50"
          >
            {tc("create")}
          </button>
        </div>
      </form>
    </div>
  );
}
