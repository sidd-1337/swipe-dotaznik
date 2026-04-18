"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Questionnaire } from "@/types";
import {
  Plus,
  ClipboardList,
  Eye,
  Edit,
  Trash2,
  Link as LinkIcon,
  BarChart3,
  TrendingUp,
} from "lucide-react";
import clsx from "clsx";

export default function QuestionnairesPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    loadQuestionnaires();
  }, []);

  const loadQuestionnaires = async () => {
    try {
      const data = await api.get<Questionnaire[]>("/questionnaires");
      setQuestionnaires(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se načíst dotazníky.");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm(t("deleteConfirm"))) return;
    try {
      await api.delete(`/questionnaires/${id}`);
      setQuestionnaires((prev) => prev.filter((q) => q.id !== id));
    } catch (err) {
      alert(err instanceof Error ? err.message : "Smazání se nezdařilo.");
    }
  };

  const handleCopyLink = (q: Questionnaire) => {
    const link = `${window.location.origin}/cs/q/${q.share_token}`;
    navigator.clipboard.writeText(link);
    setCopiedId(q.id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const activeCount = questionnaires.filter((q) => q.is_active).length;
  const totalResponses = questionnaires.reduce(
    (acc, q) => acc + q.session_count,
    0
  );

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
            onClick={() => { setError(null); setLoading(true); loadQuestionnaires(); }}
            className="px-4 py-2 bg-primary text-white rounded-lg text-sm"
          >
            Zkusit znovu
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">
            {t("questionnaires")}
          </h1>
          <p className="text-text-secondary mt-1">
            Spravujte své dotazníky a sledujte výsledky
          </p>
        </div>
        <button
          onClick={() => router.push("/cs/admin/questionnaires/new")}
          className="flex items-center gap-2 px-5 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors"
        >
          <Plus className="w-5 h-5" />
          {t("newQuestionnaire")}
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <div className="bg-white rounded-xl p-5 border border-gray-100">
          <p className="text-text-secondary text-sm">{t("totalQuestionnaires")}</p>
          <p className="text-3xl font-bold text-text-primary mt-1">
            {questionnaires.length}
          </p>
        </div>
        <div className="bg-white rounded-xl p-5 border border-gray-100">
          <p className="text-text-secondary text-sm">{t("activeQuestionnaires")}</p>
          <p className="text-3xl font-bold text-accent mt-1">{activeCount}</p>
        </div>
        <div className="bg-white rounded-xl p-5 border border-gray-100">
          <p className="text-text-secondary text-sm">{t("totalResponses")}</p>
          <p className="text-3xl font-bold text-text-primary mt-1">
            {totalResponses}
          </p>
        </div>
      </div>

      {/* Questionnaire list */}
      {questionnaires.length === 0 ? (
        <div className="bg-white rounded-2xl border border-gray-100 p-12 text-center">
          <ClipboardList className="w-12 h-12 text-text-secondary mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-text-primary">
            {t("noQuestionnaires")}
          </h3>
          <p className="text-text-secondary mt-1">{t("createFirst")}</p>
        </div>
      ) : (
        <div className="space-y-4">
          {questionnaires.map((q) => (
            <div
              key={q.id}
              className="bg-white rounded-xl border border-gray-100 p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <h3 className="text-lg font-semibold text-text-primary">
                      {q.title}
                    </h3>
                    <span
                      className={clsx(
                        "px-2 py-0.5 rounded-full text-xs font-medium",
                        q.is_active
                          ? "bg-green-100 text-green-700"
                          : "bg-gray-100 text-gray-500"
                      )}
                    >
                      {q.is_active ? tc("active") : tc("inactive")}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
                      {q.is_adaptive ? t("adaptive") : t("sequential")}
                    </span>
                  </div>
                  {q.description && (
                    <p className="text-text-secondary text-sm mt-1">
                      {q.description}
                    </p>
                  )}
                  <div className="flex items-center gap-4 mt-3 text-sm text-text-secondary">
                    <span>{q.question_count} otázek</span>
                    <span>{q.session_count} odpovědí</span>
                    <span>
                      {new Date(q.created_at).toLocaleDateString("cs-CZ")}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleCopyLink(q)}
                    className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-text-secondary"
                    title={t("copyLink")}
                  >
                    <LinkIcon className="w-4 h-4" />
                  </button>
                  {copiedId === q.id && (
                    <span className="text-xs text-accent">{tc("copied")}</span>
                  )}
                  <button
                    onClick={() =>
                      router.push(`/cs/admin/questionnaires/${q.id}/questions`)
                    }
                    className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-text-secondary"
                    title={t("editQuestions")}
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() =>
                      router.push(`/cs/admin/questionnaires/${q.id}/results`)
                    }
                    className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-text-secondary"
                    title={t("results")}
                  >
                    <BarChart3 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() =>
                      router.push(`/cs/admin/questionnaires/${q.id}/analytics`)
                    }
                    className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-text-secondary"
                    title="Analýza"
                  >
                    <TrendingUp className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => q.share_token && window.open(`/cs/q/${q.share_token}`, "_blank")}
                    className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-text-secondary"
                    title={t("preview")}
                  >
                    <Eye className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(q.id)}
                    className="p-2 rounded-lg hover:bg-red-50 transition-colors text-danger"
                    title={tc("delete")}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
