"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Questionnaire, ResultsSummary, SessionResult } from "@/types";
import { ArrowLeft, Download, ChevronDown, ChevronUp, ChevronLeft, ChevronRight, TrendingUp, Inbox } from "lucide-react";
import clsx from "clsx";
import PageTransition from "@/components/ui/PageTransition";
import Breadcrumbs from "@/components/ui/Breadcrumbs";
import EmptyState from "@/components/ui/EmptyState";
import { CardSkeleton, StatCardSkeleton } from "@/components/ui/Skeleton";
import { useAdminTheme } from "@/lib/adminTheme";

const PAGE_SIZE = 100;

export default function ResultsPage() {
  const t = useTranslations("results");
  const ta = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [summary, setSummary] = useState<ResultsSummary | null>(null);
  const [sessions, setSessions] = useState<SessionResult[]>([]);
  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedSession, setExpandedSession] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [totalCount, setTotalCount] = useState(0);

  useEffect(() => {
    loadData();
  }, [questionnaireId, page]);

  const loadData = async () => {
    try {
      const [summaryData, resultsData, questionnaireData] = await Promise.all([
        api.get<ResultsSummary>(
          `/questionnaires/${questionnaireId}/results/summary`
        ),
        api.get<{ sessions: SessionResult[]; total_count: number }>(
          `/questionnaires/${questionnaireId}/results?limit=${PAGE_SIZE}&offset=${page * PAGE_SIZE}`
        ),
        api.get<Questionnaire>(`/questionnaires/${questionnaireId}`),
      ]);
      setSummary(summaryData);
      setSessions(resultsData.sessions);
      setTotalCount(resultsData.total_count);
      setQuestionnaire(questionnaireData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se načíst výsledky.");
    } finally {
      setLoading(false);
    }
  };

  // Klasifikace dle cut-pointů (zrcadlí backend classify): index = počet cut-pointů ≤ θ.
  // Verdikt vidí jen administrátor; respondentovi se nezobrazuje.
  const cutPoints = questionnaire?.cut_points ?? null;
  const categoryLabels = questionnaire?.category_labels ?? null;
  const categoryFor = (theta: number): string | null => {
    if (!cutPoints || cutPoints.length === 0) return null;
    const idx = cutPoints.reduce((acc, cp) => acc + (theta >= cp ? 1 : 0), 0);
    return categoryLabels && idx < categoryLabels.length
      ? categoryLabels[idx]
      : `${t("category")} ${idx + 1}`;
  };

  // simple = jen položkové odpovědi (yes/no/dk po otázkách); jinak plný export.
  const handleExportCsv = async (simple = false) => {
    try {
      const token = api.getToken();
      const res = await fetch(
        `/api/v1/questionnaires/${questionnaireId}/export/csv${simple ? "?simple=true" : ""}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (!res.ok) throw new Error(`Export selhal (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${simple ? "responses" : "results"}_${questionnaireId}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Export CSV se nezdařil.");
    }
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto">
        <div className={clsx("h-4 w-64 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className={clsx("h-7 w-48 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
        </div>
        <div className="space-y-3">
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
          <button type="button" onClick={() => { setError(null); setLoading(true); loadData(); }} className={clsx("px-4 py-2 btn-warm text-white rounded-lg text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2", night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]")}>Zkusit znovu</button>
        </div>
      </div>
    );
  }

  return (
    <PageTransition>
    <div className="max-w-5xl mx-auto">
      <Breadcrumbs
        items={[
          { label: ta("questionnaires"), href: `/${locale}/admin/questionnaires` },
          { label: t("title") },
        ]}
      />
      <button
        onClick={() => router.push(`/${locale}/admin/questionnaires`)}
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">{t("title")}</h1>
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() =>
              router.push(`/${locale}/admin/questionnaires/${questionnaireId}/analytics`)
            }
            className={clsx(
              "flex items-center gap-2 px-5 py-3 font-semibold rounded-xl border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
              night
                ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20 focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50 focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
            )}
          >
            <TrendingUp className="w-4 h-4" />
            Analýza
          </button>
          <button
            type="button"
            onClick={() => handleExportCsv(true)}
            className={clsx(
              "flex items-center gap-2 px-5 py-3 font-semibold rounded-xl border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
              night
                ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20 focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50 focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
            )}
          >
            <Download className="w-4 h-4" />
            {ta("exportResponses")}
          </button>
          <button
            type="button"
            onClick={() => handleExportCsv(false)}
            className={clsx(
              "flex items-center gap-2 px-5 py-3 btn-warm text-white font-semibold rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2",
              night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]"
            )}
          >
            <Download className="w-4 h-4" />
            {ta("exportCsv")}
          </button>
        </div>
      </div>

      {/* Summary */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
          <div className="bg-surface rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">{t("totalSessions")}</p>
            <p className="text-3xl font-bold mt-1">{summary.total_sessions}</p>
          </div>
          <div className="bg-surface rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">
              {t("completedSessions")}
            </p>
            <p className="text-3xl font-bold text-accent mt-1">
              {summary.completed_sessions}
            </p>
          </div>
          <div className="bg-surface rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">
              {t("completionRate")}
            </p>
            <p className="text-3xl font-bold mt-1">
              {(summary.completion_rate * 100).toFixed(0)}%
            </p>
          </div>
          <div className="bg-surface rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">Celkem odpovědí</p>
            <p className="text-3xl font-bold mt-1">{summary.total_answers}</p>
          </div>
        </div>
      )}

      {/* Sessions */}
      {sessions.length === 0 ? (
        <EmptyState icon={Inbox} title={t("noResults")} theme={theme} />
      ) : (
        <div className="space-y-3">
          {sessions.map((s) => (
            <div
              key={s.session_id}
              className="bg-surface rounded-xl border border-border-card shadow-card"
            >
              <button
                onClick={() =>
                  setExpandedSession(
                    expandedSession === s.session_id ? null : s.session_id
                  )
                }
                className="w-full p-5 flex items-center justify-between text-left"
              >
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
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
                  {s.is_simulated === true && (
                    <span
                      className={clsx(
                        "px-2 py-0.5 rounded-full text-xs font-medium",
                        night ? "bg-violet-400/15 text-violet-300" : "bg-violet-100 text-violet-700"
                      )}
                    >
                      {t("simulated")}
                    </span>
                  )}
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
                  {s.is_completed && categoryFor(s.theta) && (
                    <span
                      className={clsx(
                        "px-2 py-0.5 rounded-full text-xs font-medium",
                        night ? "bg-indigo-400/15 text-indigo-300" : "bg-indigo-100 text-indigo-700"
                      )}
                    >
                      {t("category")}: {categoryFor(s.theta)}
                    </span>
                  )}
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
                      <tr className="border-b border-border-card">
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
                        <tr key={a.question_id} className={clsx("border-b", night ? "border-white/5" : "border-gray-50")}>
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
                                a.response === "dk" &&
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

          {totalCount > PAGE_SIZE && (
            <div className="flex items-center justify-between pt-3">
              <button
                type="button"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
                className={clsx(
                  "flex items-center gap-2 px-4 py-2 text-sm font-semibold rounded-xl border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:opacity-40 disabled:pointer-events-none",
                  night
                    ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20 focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                    : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50 focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
                )}
              >
                <ChevronLeft className="w-4 h-4" aria-hidden="true" />
                {t("pagination.previous")}
              </button>
              <span className="text-sm text-text-secondary">
                {t("pagination.pageInfo", {
                  from: page * PAGE_SIZE + 1,
                  to: Math.min((page + 1) * PAGE_SIZE, totalCount),
                  total: totalCount,
                })}
              </span>
              <button
                type="button"
                onClick={() => setPage((p) => p + 1)}
                disabled={(page + 1) * PAGE_SIZE >= totalCount}
                className={clsx(
                  "flex items-center gap-2 px-4 py-2 text-sm font-semibold rounded-xl border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:opacity-40 disabled:pointer-events-none",
                  night
                    ? "bg-white/10 border-white/15 text-zinc-100 hover:bg-white/20 focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                    : "bg-white border-amber-900/15 text-zinc-800 hover:bg-amber-50 focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
                )}
              >
                {t("pagination.next")}
                <ChevronRight className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
          )}
        </div>
      )}
    </div>
    </PageTransition>
  );
}
