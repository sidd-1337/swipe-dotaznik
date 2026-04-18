"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { ResultsSummary, SessionResult } from "@/types";
import { ArrowLeft, Download, ChevronDown, ChevronUp, TrendingUp } from "lucide-react";
import clsx from "clsx";

export default function ResultsPage() {
  const t = useTranslations("results");
  const ta = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;

  const [summary, setSummary] = useState<ResultsSummary | null>(null);
  const [sessions, setSessions] = useState<SessionResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedSession, setExpandedSession] = useState<string | null>(null);

  useEffect(() => {
    loadData();
  }, [questionnaireId]);

  const loadData = async () => {
    try {
      const [summaryData, resultsData] = await Promise.all([
        api.get<ResultsSummary>(
          `/questionnaires/${questionnaireId}/results/summary`
        ),
        api.get<{ sessions: SessionResult[] }>(
          `/questionnaires/${questionnaireId}/results`
        ),
      ]);
      setSummary(summaryData);
      setSessions(resultsData.sessions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se načíst výsledky.");
    } finally {
      setLoading(false);
    }
  };

  const handleExportCsv = async () => {
    try {
      const token = api.getToken();
      const res = await fetch(
        `/api/v1/questionnaires/${questionnaireId}/export/csv`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (!res.ok) throw new Error(`Export selhal (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `results_${questionnaireId}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Export CSV se nezdařil.");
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
          <button onClick={() => { setError(null); setLoading(true); loadData(); }} className="px-4 py-2 bg-primary text-white rounded-lg text-sm">Zkusit znovu</button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto">
      <button
        onClick={() =>
          router.push(`/cs/admin/questionnaires/${questionnaireId}/questions`)
        }
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-text-primary">{t("title")}</h1>
        <div className="flex items-center gap-3">
          <button
            onClick={() =>
              router.push(`/cs/admin/questionnaires/${questionnaireId}/analytics`)
            }
            className="flex items-center gap-2 px-5 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-xl transition-colors"
          >
            <TrendingUp className="w-4 h-4" />
            Analýza
          </button>
          <button
            onClick={handleExportCsv}
            className="flex items-center gap-2 px-5 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors"
          >
            <Download className="w-4 h-4" />
            {ta("exportCsv")}
          </button>
        </div>
      </div>

      {/* Summary */}
      {summary && (
        <div className="grid grid-cols-4 gap-4 mb-8">
          <div className="bg-white rounded-xl p-5 border border-gray-100">
            <p className="text-text-secondary text-sm">{t("totalSessions")}</p>
            <p className="text-3xl font-bold mt-1">{summary.total_sessions}</p>
          </div>
          <div className="bg-white rounded-xl p-5 border border-gray-100">
            <p className="text-text-secondary text-sm">
              {t("completedSessions")}
            </p>
            <p className="text-3xl font-bold text-accent mt-1">
              {summary.completed_sessions}
            </p>
          </div>
          <div className="bg-white rounded-xl p-5 border border-gray-100">
            <p className="text-text-secondary text-sm">
              {t("completionRate")}
            </p>
            <p className="text-3xl font-bold mt-1">
              {(summary.completion_rate * 100).toFixed(0)}%
            </p>
          </div>
          <div className="bg-white rounded-xl p-5 border border-gray-100">
            <p className="text-text-secondary text-sm">Celkem odpovědí</p>
            <p className="text-3xl font-bold mt-1">{summary.total_answers}</p>
          </div>
        </div>
      )}

      {/* Sessions */}
      {sessions.length === 0 ? (
        <div className="bg-white rounded-2xl border border-gray-100 p-12 text-center">
          <p className="text-text-secondary">{t("noResults")}</p>
        </div>
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div
              key={s.session_id}
              className="bg-white rounded-xl border border-gray-100"
            >
              <button
                onClick={() =>
                  setExpandedSession(
                    expandedSession === s.session_id ? null : s.session_id
                  )
                }
                className="w-full p-5 flex items-center justify-between text-left"
              >
                <div className="flex items-center gap-4">
                  <span
                    className={clsx(
                      "px-2 py-0.5 rounded-full text-xs font-medium",
                      s.is_completed
                        ? "bg-green-100 text-green-700"
                        : "bg-yellow-100 text-yellow-700"
                    )}
                  >
                    {s.is_completed ? t("completed") : t("inProgress")}
                  </span>
                  <span className="text-sm text-text-secondary">
                    {s.started_at
                      ? new Date(s.started_at).toLocaleString("cs-CZ")
                      : ""}
                  </span>
                  <span className="text-sm text-text-secondary">
                    {t("answersCount")}: {s.answers_count}
                  </span>
                  <span className="text-sm text-text-secondary">
                    {t("theta")}: {s.theta.toFixed(2)}
                  </span>
                </div>
                {expandedSession === s.session_id ? (
                  <ChevronUp className="w-4 h-4 text-text-secondary" />
                ) : (
                  <ChevronDown className="w-4 h-4 text-text-secondary" />
                )}
              </button>

              {expandedSession === s.session_id && (
                <div className="px-5 pb-5">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-100">
                        <th className="text-left py-2 text-text-secondary font-medium">
                          Otázka
                        </th>
                        <th className="text-left py-2 text-text-secondary font-medium">
                          {t("response")}
                        </th>
                        <th className="text-left py-2 text-text-secondary font-medium">
                          {t("certainty")}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {s.answers.map((a) => (
                        <tr key={a.question_id} className="border-b border-gray-50">
                          <td className="py-2 text-text-primary">
                            {a.question_text}
                          </td>
                          <td className="py-2">
                            <span
                              className={clsx(
                                "px-2 py-0.5 rounded text-xs font-medium",
                                a.response === "yes" &&
                                  "bg-green-100 text-green-700",
                                a.response === "no" &&
                                  "bg-red-100 text-red-700",
                                a.response === "unknown" &&
                                  "bg-blue-100 text-blue-700"
                              )}
                            >
                              {a.response === "yes"
                                ? "Ano"
                                : a.response === "no"
                                ? "Ne"
                                : "Nevím"}
                            </span>
                          </td>
                          <td className="py-2 text-text-secondary">
                            {a.fuzzy_certainty != null
                              ? `${(a.fuzzy_certainty * 100).toFixed(0)}%`
                              : "-"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
