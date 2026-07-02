"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Analytics, SessionResult } from "@/types";
import {
  ArrowLeft,
  Download,
  BarChart3,
  Brain,
  MousePointerClick,
  Users,
  TrendingUp,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import clsx from "clsx";
import Histogram from "@/components/charts/Histogram";
import LineChart from "@/components/charts/LineChart";
import ScatterPlot from "@/components/charts/ScatterPlot";
import InfoTooltip from "@/components/ui/InfoTooltip";
import PageTransition from "@/components/ui/PageTransition";
import Breadcrumbs from "@/components/ui/Breadcrumbs";
import EmptyState from "@/components/ui/EmptyState";
import { CardSkeleton, StatCardSkeleton } from "@/components/ui/Skeleton";
import { useAdminTheme } from "@/lib/adminTheme";

type TabId = "overview" | "items" | "irt" | "swipe" | "sessions";

const TAB_ICONS: Record<TabId, React.ElementType> = {
  overview: BarChart3,
  items: TrendingUp,
  irt: Brain,
  swipe: MousePointerClick,
  sessions: Users,
};

export default function AnalyticsPage() {
  const t = useTranslations("analytics");
  const tc = useTranslations("common");
  const tr = useTranslations("results");
  const ta = useTranslations("admin");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [sessions, setSessions] = useState<SessionResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [expandedSession, setExpandedSession] = useState<string | null>(null);
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);

  const handleTabKeyDown = (
    event: React.KeyboardEvent<HTMLButtonElement>,
    currentIndex: number,
    tabList: TabId[]
  ) => {
    let nextIndex = currentIndex;
    switch (event.key) {
      case "ArrowRight":
        nextIndex = (currentIndex + 1) % tabList.length;
        break;
      case "ArrowLeft":
        nextIndex = (currentIndex - 1 + tabList.length) % tabList.length;
        break;
      case "Home":
        nextIndex = 0;
        break;
      case "End":
        nextIndex = tabList.length - 1;
        break;
      default:
        return;
    }
    event.preventDefault();
    setActiveTab(tabList[nextIndex]);
    tabRefs.current[nextIndex]?.focus();
  };

  const loadData = useCallback(async () => {
    try {
      const analyticsData = await api.get<Analytics>(
        `/questionnaires/${questionnaireId}/analytics`
      );
      // Výsledky se stránkují (limit max 1000), proto se načítají všechny stránky.
      const limit = 1000;
      const allSessions: SessionResult[] = [];
      let totalCount = 0;
      do {
        const resultsData = await api.get<{
          sessions: SessionResult[];
          total_count: number;
        }>(
          `/questionnaires/${questionnaireId}/results?limit=${limit}&offset=${allSessions.length}`
        );
        totalCount = resultsData.total_count;
        if (resultsData.sessions.length === 0) break;
        allSessions.push(...resultsData.sessions);
      } while (allSessions.length < totalCount);
      setAnalytics(analyticsData);
      setSessions(allSessions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nepodařilo se načíst analytiku.");
    } finally {
      setLoading(false);
    }
  }, [questionnaireId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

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

  const formatTime = (seconds: number) => {
    if (seconds < 1) return `${(seconds * 1000).toFixed(0)} ms`;
    if (seconds < 60) return `${Math.round(seconds)} ${t("completion.seconds")}`;
    return `${(seconds / 60).toFixed(1)} ${t("completion.minutes")}`;
  };

  const getAlphaInterpretation = (alpha: number) => {
    if (alpha >= 0.9) return { key: "excellent", color: night ? "text-emerald-300 bg-emerald-400/15" : "text-green-600 bg-green-50" };
    if (alpha >= 0.8) return { key: "good", color: night ? "text-blue-300 bg-blue-400/15" : "text-blue-600 bg-blue-50" };
    if (alpha >= 0.7) return { key: "acceptable", color: night ? "text-cyan-300 bg-cyan-400/15" : "text-cyan-600 bg-cyan-50" };
    if (alpha >= 0.6) return { key: "questionable", color: night ? "text-yellow-300 bg-yellow-400/15" : "text-yellow-600 bg-yellow-50" };
    if (alpha >= 0.5) return { key: "poor", color: night ? "text-orange-300 bg-orange-400/15" : "text-orange-600 bg-orange-50" };
    return { key: "unacceptable", color: night ? "text-red-300 bg-red-400/15" : "text-red-600 bg-red-50" };
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto">
        <div className={clsx("h-4 w-64 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className={clsx("h-7 w-48 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className="grid grid-cols-4 gap-4 mb-8">
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
        </div>
        <div className="space-y-4">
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
          <button type="button" onClick={() => { setError(null); setLoading(true); loadData(); }} className={clsx("px-4 py-2 btn-warm text-white rounded-lg text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2", night ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]")}>Zkusit znovu</button>
        </div>
      </div>
    );
  }

  if (!analytics || !analytics.descriptive) {
    return (
      <div className="max-w-6xl mx-auto">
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
        <EmptyState icon={BarChart3} title={t("noData")} theme={theme} />
      </div>
    );
  }

  const tabs: TabId[] = ["overview", "items", "irt", "swipe", "sessions"];

  return (
    <PageTransition>
    <div className="max-w-6xl mx-auto">
      <Breadcrumbs
        items={[
          { label: ta("questionnaires"), href: `/${locale}/admin/questionnaires` },
          { label: t("title") },
        ]}
      />
      {/* Header */}
      <button
        onClick={() => router.push(`/${locale}/admin/questionnaires`)}
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">{t("title")}</h1>
        <div className="flex items-center gap-3">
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

      {/* Tabs */}
      <div
        role="tablist"
        aria-label={t("title")}
        className={clsx(
          "flex gap-1 mb-6 rounded-xl p-1",
          night ? "bg-white/5" : "bg-gray-100"
        )}
      >
        {tabs.map((tab, idx) => {
          const Icon = TAB_ICONS[tab];
          const isActive = activeTab === tab;
          return (
            <button
              key={tab}
              ref={(el) => {
                tabRefs.current[idx] = el;
              }}
              role="tab"
              id={`tab-${tab}`}
              aria-selected={isActive}
              tabIndex={isActive ? 0 : -1}
              onClick={() => setActiveTab(tab)}
              onKeyDown={(e) => handleTabKeyDown(e, idx, tabs)}
              className={clsx(
                "flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all flex-1 justify-center",
                isActive
                  ? "bg-surface text-text-primary shadow-sm"
                  : "text-text-secondary hover:text-text-primary"
              )}
            >
              <Icon className="w-4 h-4" aria-hidden="true" />
              <span className="hidden sm:inline">{t(`tabs.${tab}`)}</span>
              <span className="sr-only sm:hidden">{t(`tabs.${tab}`)}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {activeTab === "overview" && (
        <div role="tabpanel" id="panel-overview" aria-labelledby="tab-overview">
          <OverviewTab analytics={analytics} sessions={sessions} t={t} formatTime={formatTime} getAlphaInterpretation={getAlphaInterpretation} night={night} />
        </div>
      )}
      {activeTab === "items" && (
        <div role="tabpanel" id="panel-items" aria-labelledby="tab-items">
          <ItemsTab analytics={analytics} t={t} night={night} />
        </div>
      )}
      {activeTab === "irt" && (
        <div role="tabpanel" id="panel-irt" aria-labelledby="tab-irt">
          <IRTTab analytics={analytics} t={t} night={night} />
        </div>
      )}
      {activeTab === "swipe" && (
        <div role="tabpanel" id="panel-swipe" aria-labelledby="tab-swipe">
          <SwipeTab analytics={analytics} t={t} night={night} />
        </div>
      )}
      {activeTab === "sessions" && (
        <div role="tabpanel" id="panel-sessions" aria-labelledby="tab-sessions">
          <SessionsTab
            sessions={sessions}
            expandedSession={expandedSession}
            setExpandedSession={setExpandedSession}
            tr={tr}
            t={t}
            night={night}
          />
        </div>
      )}
    </div>
    </PageTransition>
  );
}

/* =========================================
   TAB: Overview
   ========================================= */
function OverviewTab({
  analytics,
  sessions,
  t,
  formatTime,
  getAlphaInterpretation,
  night,
}: {
  analytics: Analytics;
  sessions: SessionResult[];
  t: ReturnType<typeof useTranslations>;
  formatTime: (s: number) => string;
  getAlphaInterpretation: (a: number) => { key: string; color: string };
  night: boolean;
}) {
  const desc = analytics.descriptive;
  const comp = analytics.completion_stats;
  const rel = analytics.reliability;
  const eng = analytics.engagement_correlation;
  const scatterPoints = sessions
    .filter((s) => s.is_completed && s.is_evaluable)
    .map((s) => ({
      x: s.base_score,
      y: s.engagement_score,
      label: `θ = ${s.theta.toFixed(2)}`,
    }));

  return (
    <div className="space-y-6">
      {/* Completion stats cards */}
      {comp && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label={t("completion.totalSessions")} value={comp.total_sessions} />
          <StatCard
            label={t("completion.completed")}
            value={comp.completed}
            accent="text-green-600"
          />
          <StatCard
            label={t("completion.completionRate")}
            value={`${comp.completion_rate}%`}
          />
          <StatCard
            label={t("completion.avgTime")}
            value={formatTime(comp.avg_completion_time_seconds)}
          />
        </div>
      )}

      {/* Descriptive stats */}
      {desc ? (
        <>
        {comp && comp.completed > desc.n && (
          <div
            className={clsx(
              "border rounded-xl px-4 py-3 text-sm",
              night
                ? "bg-sky-500/10 border-sky-500/30 text-sky-200"
                : "bg-blue-50 border-blue-200 text-blue-900"
            )}
          >
            {t("descriptive.evaluabilityNote", { evaluable: desc.n, completed: comp.completed })}
          </div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Raw score */}
          <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
            <h3 className="font-semibold text-text-primary mb-4 flex items-center">
              {t("descriptive.title")}: {t("descriptive.scoreContent")}
              <InfoTooltip text={t("tooltips.scoreContent")} />
            </h3>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <StatRow label={t("descriptive.respondents")} value={desc.n} />
              <StatRow label={t("descriptive.mean")} value={desc.score.mean.toFixed(2)} />
              <StatRow label={t("descriptive.median")} value={desc.score.median.toFixed(2)} />
              <StatRow label={t("descriptive.std")} value={desc.score.std.toFixed(2)} />
              <StatRow label={t("descriptive.min")} value={desc.score.min.toFixed(2)} />
              <StatRow label={t("descriptive.max")} value={desc.score.max.toFixed(2)} />
              <StatRow label={t("descriptive.q1")} value={desc.score.q1.toFixed(2)} />
              <StatRow label={t("descriptive.q3")} value={desc.score.q3.toFixed(2)} />
            </div>
          </div>

          {/* Engagement score */}
          <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
            <h3 className="font-semibold text-text-primary mb-4 flex items-center">
              {t("descriptive.title")}: {t("descriptive.scoreEngagement")}
              <InfoTooltip text={t("tooltips.scoreEngagement")} />
            </h3>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <StatRow label={t("descriptive.respondents")} value={desc.n} />
              <StatRow label={t("descriptive.mean")} value={desc.engagement_score.mean.toFixed(2)} />
              <StatRow label={t("descriptive.median")} value={desc.engagement_score.median.toFixed(2)} />
              <StatRow label={t("descriptive.std")} value={desc.engagement_score.std.toFixed(2)} />
              <StatRow label={t("descriptive.min")} value={desc.engagement_score.min.toFixed(2)} />
              <StatRow label={t("descriptive.max")} value={desc.engagement_score.max.toFixed(2)} />
              <StatRow label={t("descriptive.q1")} value={desc.engagement_score.q1.toFixed(2)} />
              <StatRow label={t("descriptive.q3")} value={desc.engagement_score.q3.toFixed(2)} />
            </div>
          </div>

          {/* Theta stats: jen u adaptivního režimu (sekvenční θ neodhaduje) */}
          {desc.theta && (
          <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
            <h3 className="font-semibold text-text-primary mb-4 flex items-center">
              {t("descriptive.title")}: {t("descriptive.theta")}
              <InfoTooltip text={t("tooltips.theta")} />
            </h3>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <StatRow label={t("descriptive.respondents")} value={desc.n} />
              <StatRow label={t("descriptive.mean")} value={desc.theta.mean.toFixed(3)} />
              <StatRow label={t("descriptive.median")} value={desc.theta.median.toFixed(3)} />
              <StatRow label={t("descriptive.std")} value={desc.theta.std.toFixed(3)} />
              <StatRow label={t("descriptive.min")} value={desc.theta.min.toFixed(3)} />
              <StatRow label={t("descriptive.max")} value={desc.theta.max.toFixed(3)} />
              <StatRow label={t("descriptive.q1")} value={desc.theta.q1.toFixed(3)} />
              <StatRow label={t("descriptive.q3")} value={desc.theta.q3.toFixed(3)} />
            </div>
          </div>
          )}
        </div>
        </>
      ) : (
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-8 text-center">
          <p className="text-text-secondary">{t("noData")}</p>
        </div>
      )}

      {/* Reliability: větveno dle režimu: classical = Cronbach α/SEM, irt = IRT reliabilita + Ø SE(θ) */}
      {rel && rel.method === "irt" && (
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
          <h3 className="font-semibold text-text-primary mb-4">{t("reliability.irtTitle")}</h3>
          <div className="flex items-center gap-6 flex-wrap">
            <div>
              <p className="text-sm text-text-secondary flex items-center">{t("reliability.irtReliability")}<InfoTooltip text={t("tooltips.irtReliability")} /></p>
              <p className="text-3xl font-bold mt-1 text-text-primary">{(rel.reliability ?? 0).toFixed(3)}</p>
              <span
                className={clsx(
                  "inline-block mt-1 px-2 py-0.5 rounded text-xs font-medium",
                  getAlphaInterpretation(rel.reliability ?? 0).color
                )}
              >
                {t(`reliability.interpretationIrt.${getAlphaInterpretation(rel.reliability ?? 0).key}`)}
              </span>
            </div>
            <div className="text-sm space-y-1 text-text-secondary">
              <p>
                <span className="inline-flex items-center">{t("reliability.meanSe")}<InfoTooltip text={t("tooltips.meanSe")} /></span>: <strong>{(rel.mean_se ?? 0).toFixed(3)}</strong>
              </p>
              {rel.marginal_reliability != null && (
                <p>{t("reliability.marginalReliability")}: <strong>{rel.marginal_reliability.toFixed(3)}</strong></p>
              )}
              <p>{t("reliability.nItemsAvg")}: <strong>{rel.n_items}</strong></p>
              <p>{t("reliability.nRespondents")}: <strong>{rel.n_respondents}</strong></p>
            </div>
          </div>
        </div>
      )}
      {rel && rel.method === "classical" && (
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
          <h3 className="font-semibold text-text-primary mb-4">
            {t("reliability.title")}
          </h3>
          <div className="flex items-center gap-6 flex-wrap">
            <div>
              <p className="text-sm text-text-secondary flex items-center">{t("reliability.cronbachAlpha")}<InfoTooltip text={t("tooltips.cronbachAlpha")} /></p>
              <p className="text-3xl font-bold mt-1 text-text-primary">{(rel.alpha ?? 0).toFixed(3)}</p>
              <span
                className={clsx(
                  "inline-block mt-1 px-2 py-0.5 rounded text-xs font-medium",
                  getAlphaInterpretation(rel.alpha ?? 0).color
                )}
              >
                {t(
                  `reliability.interpretation.${getAlphaInterpretation(rel.alpha ?? 0).key}`
                )}
              </span>
            </div>
            <div className="text-sm space-y-1 text-text-secondary">
              <p>
                <span className="inline-flex items-center">{t("reliability.sem")}<InfoTooltip text={t("tooltips.sem")} /></span>: <strong>{(rel.sem ?? 0).toFixed(3)}</strong>
              </p>
              <p>
                {t("reliability.nItems")}: <strong>{rel.n_items}</strong>
              </p>
              <p>
                {t("reliability.nRespondents")}:{" "}
                <strong>{rel.n_respondents}</strong>
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Distribuce kategorií (screening, cut-pointy) */}
      {analytics.classification && analytics.classification.categories.length > 0 && (
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
          <h3 className="font-semibold text-text-primary mb-1">{t("classification.title")}</h3>
          <p className="text-sm text-text-secondary mb-4">
            {t("classification.subtitle", { n: analytics.classification.n_respondents })}
          </p>
          <div className="space-y-2">
            {analytics.classification.categories.map((cat) => {
              const total = analytics.classification!.n_respondents || 1;
              return (
                <div key={cat.index} className="flex items-center gap-3">
                  <span className="text-sm text-text-secondary w-40 shrink-0 truncate" title={cat.label}>
                    {cat.label}
                  </span>
                  <div className={clsx("flex-1 h-7 rounded-lg overflow-hidden relative", night ? "bg-white/10" : "bg-gray-100")}>
                    <div
                      className="h-full rounded-lg bg-indigo-400 transition-all"
                      style={{ width: `${(cat.count / total) * 100}%` }}
                    />
                    <span className={clsx("absolute inset-0 flex items-center px-2 text-xs font-medium", night ? "text-zinc-100" : "text-gray-700")}>
                      {cat.count} · {cat.pct}%
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Engagement correlation */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4 flex items-center">
          {t("engagementCorrelation.title")}
          <InfoTooltip text={t("tooltips.engagementCorrelation")} />
        </h3>
        {eng && eng.pearson_r !== null && scatterPoints.length >= 2 ? (
          <>
            <ScatterPlot
              data={scatterPoints}
              xLabel={t("engagementCorrelation.axisBase")}
              yLabel={t("engagementCorrelation.axisEngagement")}
              showIdentity
              width={700}
              height={300}
              night={night}
            />
            <p className="text-sm text-text-secondary text-center mt-2">
              {t("engagementCorrelation.caption", {
                r: eng.pearson_r.toFixed(3),
                n: eng.n,
              })}
            </p>
          </>
        ) : (
          <p className="text-sm text-text-secondary text-center py-8">
            {eng && eng.pearson_r === null
              ? t("engagementCorrelation.captionZeroVariance")
              : t("engagementCorrelation.captionInsufficient")}
          </p>
        )}
      </div>

      {/* Distributions: θ histogram jen u adaptivního režimu */}
      <div className={clsx("grid gap-6 grid-cols-1", analytics.theta_distribution.length > 0 && "md:grid-cols-2")}>
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
          <h3 className="font-semibold text-text-primary mb-4 flex items-center">
            {t("distribution.scoreTitle")}
            <InfoTooltip text={t("tooltips.scoreDistribution")} />
          </h3>
          <Histogram data={analytics.score_distribution} color={night ? "#818cf8" : "#6366f1"} night={night} />
        </div>
        {analytics.theta_distribution.length > 0 && (
          <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
            <h3 className="font-semibold text-text-primary mb-4 flex items-center">
              {t("distribution.thetaTitle")}
              <InfoTooltip text={t("tooltips.thetaDistribution")} />
            </h3>
            <Histogram data={analytics.theta_distribution} color={night ? "#a78bfa" : "#8b5cf6"} night={night} />
          </div>
        )}
      </div>

      {/* Theta progression */}
      {analytics.theta_progression.length > 0 && (
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
          <h3 className="font-semibold text-text-primary mb-4 flex items-center">
            {t("thetaProgression.title")}
            <InfoTooltip text={t("tooltips.thetaProgression")} />
          </h3>
          <LineChart
            data={analytics.theta_progression.map((s) => ({
              x: s.step,
              y: s.mean_theta,
            }))}
            series={[
              {
                data: analytics.theta_progression.map((s) => ({
                  x: s.step,
                  y: s.min_theta,
                })),
                color: "#94a3b8",
                label: "Min",
              },
              {
                data: analytics.theta_progression.map((s) => ({
                  x: s.step,
                  y: s.max_theta,
                })),
                color: "#94a3b8",
                label: "Max",
              },
            ]}
            color={night ? "#818cf8" : "#6366f1"}
            xLabel={t("thetaProgression.step")}
            yLabel={t("thetaProgression.meanTheta")}
            width={700}
            height={250}
            night={night}
          />
        </div>
      )}
    </div>
  );
}

/* =========================================
   TAB: Item Analysis
   ========================================= */
function ItemsTab({
  analytics,
  t,
  night,
}: {
  analytics: Analytics;
  t: ReturnType<typeof useTranslations>;
  night: boolean;
}) {
  return (
    <div className="space-y-6">
      {/* Item analysis table */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card overflow-hidden">
        <div className="p-5 border-b border-border-card">
          <h3 className="font-semibold text-text-primary">
            {t("itemAnalysis.title")}
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className={clsx("border-b border-border-card", night ? "bg-white/5" : "bg-gray-50")}>
                <th className="text-left py-3 px-4 font-medium text-text-secondary">
                  #
                </th>
                <th className="text-left py-3 px-4 font-medium text-text-secondary max-w-[200px]">
                  {t("itemAnalysis.question")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  N
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("itemAnalysis.yesPct")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("itemAnalysis.noPct")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("itemAnalysis.dkPct")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  <span className="inline-flex items-center justify-center">{t("itemAnalysis.meanCertainty")}<InfoTooltip text={t("tooltips.meanCertainty")} size={12} /></span>
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  <span className="inline-flex items-center justify-center">{t("itemAnalysis.difficultyEmpirical")}<InfoTooltip text={t("tooltips.difficultyEmpirical")} size={12} /></span>
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  <span className="inline-flex items-center justify-center">{t("itemAnalysis.pointBiserial")}<InfoTooltip text={t("tooltips.pointBiserial")} size={12} /></span>
                </th>
              </tr>
            </thead>
            <tbody>
              {analytics.item_analysis.map((item) => (
                <tr
                  key={item.question_id}
                  className={clsx(
                    "border-b",
                    night ? "border-white/5 hover:bg-white/5" : "border-gray-50 hover:bg-gray-50"
                  )}
                >
                  <td className="py-3 px-4 text-text-secondary">
                    {item.order}
                  </td>
                  <td className="py-3 px-4 text-text-primary max-w-[200px] truncate" title={item.text}>
                    {item.text}
                  </td>
                  <td className="py-3 px-4 text-center text-text-secondary">
                    {item.n_responses}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="text-green-600">{item.yes_pct}%</span>
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="text-red-600">{item.no_pct}%</span>
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="text-blue-600">{item.dk_pct}%</span>
                  </td>
                  <td className="py-3 px-4 text-center">
                    <CertaintyBadge value={item.mean_certainty} night={night} />
                  </td>
                  <td className="py-3 px-4 text-center">
                    <DifficultyBadge value={item.difficulty_empirical} night={night} />
                  </td>
                  <td className="py-3 px-4 text-center">
                    <CorrelationBadge value={item.point_biserial} night={night} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Response pattern bars */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4">
          {t("itemAnalysis.responses")}
        </h3>
        <div className="space-y-2">
          {analytics.response_patterns.map((rp) => {
            const total = rp.total || 1;
            return (
              <div key={rp.question_id} className="flex items-center gap-3">
                <span className="text-xs text-text-secondary w-6 text-right shrink-0">
                  {rp.order}
                </span>
                <div className="flex-1 min-w-0">
                  <div className={clsx("flex h-6 rounded-md overflow-hidden", night ? "bg-white/10" : "bg-gray-100")}>
                    <div
                      className="bg-green-400 transition-all flex items-center justify-center overflow-hidden"
                      style={{ width: `${(rp.yes / total) * 100}%` }}
                      title={`Ano: ${rp.yes}`}
                    >
                      {rp.yes / total >= 0.08 && (
                        <span className="text-[10px] font-semibold text-gray-900">
                          {rp.yes}
                        </span>
                      )}
                    </div>
                    <div
                      className="bg-red-400 transition-all flex items-center justify-center overflow-hidden"
                      style={{ width: `${(rp.no / total) * 100}%` }}
                      title={`Ne: ${rp.no}`}
                    >
                      {rp.no / total >= 0.08 && (
                        <span className="text-[10px] font-semibold text-gray-900">
                          {rp.no}
                        </span>
                      )}
                    </div>
                    <div
                      className="bg-blue-400 transition-all flex items-center justify-center overflow-hidden"
                      style={{ width: `${(rp.dk / total) * 100}%` }}
                      title={`Nevím: ${rp.dk}`}
                    >
                      {rp.dk / total >= 0.08 && (
                        <span className="text-[10px] font-semibold text-gray-900">
                          {rp.dk}
                        </span>
                      )}
                    </div>
                  </div>
                  <p className="text-[11px] text-text-secondary mt-0.5">
                    Ano {rp.yes} · Ne {rp.no} · Nevím {rp.dk}
                  </p>
                </div>
                <span className="text-xs text-text-secondary w-8 shrink-0">
                  {total}
                </span>
              </div>
            );
          })}
        </div>
        <div className="flex gap-4 mt-3 text-xs text-text-secondary">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-green-400" /> Ano
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-red-400" /> Ne
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-blue-400" /> Nevím
          </span>
        </div>
      </div>
    </div>
  );
}

/* =========================================
   TAB: IRT Analysis
   ========================================= */
function IRTTab({
  analytics,
  t,
  night,
}: {
  analytics: Analytics;
  t: ReturnType<typeof useTranslations>;
  night: boolean;
}) {
  const [selectedIcc, setSelectedIcc] = useState<string[]>([]);
  const iccAxis = night ? "#3f3f46" : "#e5e7eb";
  const iccGrid = night ? "#27272a" : "#f3f4f6";
  const iccTickClass = night ? "fill-zinc-400" : "fill-gray-500";

  const toggleIcc = (id: string) => {
    setSelectedIcc((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const showAllIcc = selectedIcc.length === 0;

  const irt = analytics.irt_analysis;
  if (!irt) return null;

  // TIF data
  const tifData = irt.theta_range.map((theta, i) => ({
    x: theta,
    y: irt.test_information[i],
  }));

  // SE data
  const seData = irt.theta_range.map((theta, i) => ({
    x: theta,
    y: Math.min(irt.standard_error[i], 5),
  }));

  // ICC colors
  const ICC_COLORS = [
    "#ef4444", "#f97316", "#eab308", "#22c55e", "#06b6d4",
    "#3b82f6", "#8b5cf6", "#ec4899", "#14b8a6", "#f59e0b",
    "#6366f1", "#10b981", "#e11d48", "#0ea5e9", "#a855f7",
    "#84cc16", "#f43f5e", "#2dd4bf", "#fb923c", "#818cf8",
    "#34d399", "#fbbf24", "#c084fc", "#38bdf8", "#4ade80",
  ];

  return (
    <div className="space-y-6">
      {/* TIF */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4 flex items-center">
          {t("irt.tifTitle")}
          <InfoTooltip text={t("tooltips.tif")} />
        </h3>
        <LineChart
          data={tifData}
          color={night ? "#818cf8" : "#6366f1"}
          xLabel={t("irt.thetaAxis")}
          yLabel={t("irt.information")}
          showArea
          width={700}
          height={250}
          night={night}
        />
      </div>

      {/* SE */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4 flex items-center">
          {t("irt.seTitle")}
          <InfoTooltip text={t("tooltips.se")} />
        </h3>
        <LineChart
          data={seData}
          color={night ? "#f87171" : "#ef4444"}
          xLabel={t("irt.thetaAxis")}
          yLabel={t("irt.standardError")}
          showArea
          width={700}
          height={200}
          night={night}
        />
      </div>

      {/* ICC */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4 flex items-center">
          {t("irt.iccTitle")}
          <InfoTooltip text={t("tooltips.icc")} />
        </h3>

        {/* ICC selector */}
        <div className="flex flex-wrap gap-2 mb-4">
          {irt.icc_curves.map((curve, idx) => {
            const isSelected = showAllIcc || selectedIcc.includes(curve.question_id);
            return (
              <button
                key={curve.question_id}
                onClick={() => toggleIcc(curve.question_id)}
                className={clsx(
                  "px-2 py-1 rounded text-xs font-medium border transition-all",
                  isSelected
                    ? "border-transparent text-gray-900"
                    : night
                      ? "border-white/10 text-zinc-400 bg-white/5"
                      : "border-gray-200 text-gray-600 bg-gray-50"
                )}
                style={
                  isSelected
                    ? { backgroundColor: ICC_COLORS[idx % ICC_COLORS.length] }
                    : undefined
                }
              >
                Q{curve.order}
              </button>
            );
          })}
        </div>

        {/* ICC chart */}
        {(() => {
          const visibleCurves = irt.icc_curves.filter(
            (c) => showAllIcc || selectedIcc.includes(c.question_id)
          );
          const iccLabel =
            visibleCurves.length === 0
              ? `ICC křivky: 0 z ${irt.icc_curves.length} položek vybráno`
              : `ICC křivky pro ${visibleCurves.length} z ${irt.icc_curves.length} položek (${visibleCurves.map((c) => `Q${c.order}`).join(", ")})`;
          return (
        <svg
          role="img"
          aria-label={iccLabel}
          viewBox="0 0 700 300"
          className="block mx-auto w-full"
          style={{ maxWidth: 700 }}
        >
          {/* Grid */}
          {[0, 0.25, 0.5, 0.75, 1].map((y) => {
            const sy = 20 + (1 - y) * 240;
            return (
              <g key={y}>
                <line x1={50} y1={sy} x2={680} y2={sy} stroke={iccGrid} />
                <text x={44} y={sy + 4} textAnchor="end" className={iccTickClass} fontSize={10}>
                  {y.toFixed(2)}
                </text>
              </g>
            );
          })}
          {[-4, -3, -2, -1, 0, 1, 2, 3, 4].map((x) => {
            const sx = 50 + ((x + 4) / 8) * 630;
            return (
              <text key={x} x={sx} y={280} textAnchor="middle" className={iccTickClass} fontSize={10}>
                {x}
              </text>
            );
          })}
          <line x1={50} y1={20} x2={50} y2={260} stroke={iccAxis} />
          <line x1={50} y1={260} x2={680} y2={260} stroke={iccAxis} />

          {/* ICC lines */}
          {irt.icc_curves.map((curve, idx) => {
            const isSelected =
              showAllIcc || selectedIcc.includes(curve.question_id);
            if (!isSelected) return null;
            const path = curve.probabilities
              .map((p, i) => {
                const sx = 50 + (i / (curve.probabilities.length - 1)) * 630;
                const sy = 20 + (1 - p) * 240;
                return `${i === 0 ? "M" : "L"}${sx},${sy}`;
              })
              .join(" ");
            return (
              <path
                key={curve.question_id}
                d={path}
                fill="none"
                stroke={ICC_COLORS[idx % ICC_COLORS.length]}
                strokeWidth={1.5}
                opacity={0.8}
              />
            );
          })}
        </svg>
          );
        })()}

        {/* ICC legend table */}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border-card">
                <th className="text-left py-2 px-2">#</th>
                <th className="text-left py-2 px-2">a</th>
                <th className="text-left py-2 px-2">b</th>
                <th className="text-left py-2 px-2">c</th>
                <th className="text-left py-2 px-2">{t("itemAnalysis.question")}</th>
              </tr>
            </thead>
            <tbody>
              {irt.icc_curves.map((curve, idx) => (
                <tr key={curve.question_id} className={clsx("border-b", night ? "border-white/5" : "border-gray-50")}>
                  <td className="py-1 px-2">
                    <span
                      className="inline-block w-3 h-3 rounded-full mr-1"
                      style={{ backgroundColor: ICC_COLORS[idx % ICC_COLORS.length] }}
                    />
                    Q{curve.order}
                  </td>
                  <td className="py-1 px-2">{curve.a.toFixed(2)}</td>
                  <td className="py-1 px-2">{curve.b.toFixed(2)}</td>
                  <td className="py-1 px-2">{curve.c.toFixed(2)}</td>
                  <td className="py-1 px-2 truncate max-w-[300px]" title={curve.text}>
                    {curve.text}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

/* =========================================
   TAB: Swipe Behavior
   ========================================= */
function SwipeTab({
  analytics,
  t,
  night,
}: {
  analytics: Analytics;
  t: ReturnType<typeof useTranslations>;
  night: boolean;
}) {
  const swipe = analytics.swipe_behavior;
  if (!swipe) return null;

  const responses = ["yes", "no", "dk"] as const;
  const responseLabels = { yes: "Ano", no: "Ne", dk: "Nevím" };
  const responseColors = night
    ? {
        yes: "bg-emerald-400/15 text-emerald-300",
        no: "bg-red-400/15 text-red-300",
        dk: "bg-blue-400/15 text-blue-300",
      }
    : {
        yes: "bg-green-100 text-green-700",
        no: "bg-red-100 text-red-700",
        dk: "bg-blue-100 text-blue-700",
      };

  return (
    <div className="space-y-6">
      {/* Overall stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label={t("swipe.totalAnswers")} value={swipe.total_answers} />
        <StatCard
          label={t("swipe.avgDistance")}
          value={swipe.overall.avg_distance.toFixed(3)}
          tooltip={t("tooltips.swipeDistance")}
        />
        <StatCard
          label={t("swipe.avgVelocity")}
          value={swipe.overall.avg_velocity.toFixed(3)}
          tooltip={t("tooltips.swipeVelocity")}
        />
        <StatCard
          label={t("swipe.avgCertainty")}
          value={`${(swipe.overall.avg_certainty * 100).toFixed(1)}%`}
          tooltip={t("tooltips.fuzzyCertainty")}
        />
      </div>

      {/* By response type */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4">
          {t("swipe.byResponse")}
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border-card">
                <th className="text-left py-3 px-4 font-medium text-text-secondary">
                  {t("swipe.title")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("swipe.count")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("swipe.avgDistance")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("swipe.avgVelocity")}
                </th>
                <th className="text-center py-3 px-4 font-medium text-text-secondary">
                  {t("swipe.avgCertainty")}
                </th>
              </tr>
            </thead>
            <tbody>
              {responses.map((r) => {
                const data = swipe.by_response[r];
                if (!data) return null;
                return (
                  <tr key={r} className={clsx("border-b", night ? "border-white/5" : "border-gray-50")}>
                    <td className="py-3 px-4">
                      <span
                        className={clsx(
                          "px-2 py-0.5 rounded text-xs font-medium",
                          responseColors[r]
                        )}
                      >
                        {responseLabels[r]}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">{data.count}</td>
                    <td className="py-3 px-4 text-center">
                      {data.avg_distance.toFixed(3)}
                    </td>
                    <td className="py-3 px-4 text-center">
                      {data.avg_velocity.toFixed(3)}
                    </td>
                    <td className="py-3 px-4 text-center">
                      {(data.avg_certainty * 100).toFixed(1)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Visual comparison bars */}
      <div className="bg-surface rounded-xl border border-border-card shadow-card p-5">
        <h3 className="font-semibold text-text-primary mb-4">
          {t("swipe.avgCertainty")}: {t("swipe.byResponse")}
        </h3>
        <div className="space-y-3">
          {responses.map((r) => {
            const data = swipe.by_response[r];
            if (!data) return null;
            const pct = data.avg_certainty * 100;
            const barColors = {
              yes: "bg-green-400",
              no: "bg-red-400",
              dk: "bg-blue-400",
            };
            return (
              <div key={r} className="flex items-center gap-3">
                <span className="w-16 text-sm text-text-secondary">
                  {responseLabels[r]}
                </span>
                <div className={clsx("flex-1 h-8 rounded-lg overflow-hidden relative", night ? "bg-white/10" : "bg-gray-100")}>
                  <div
                    className={clsx("h-full rounded-lg transition-all", barColors[r])}
                    style={{ width: `${pct}%` }}
                  />
                  <span className={clsx("absolute inset-0 flex items-center justify-center text-xs font-medium", night ? "text-zinc-100" : "text-gray-700")}>
                    {pct.toFixed(1)}%
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

/* =========================================
   TAB: Sessions (original results view)
   ========================================= */
function SessionsTab({
  sessions,
  expandedSession,
  setExpandedSession,
  tr,
  t,
  night,
}: {
  sessions: SessionResult[];
  expandedSession: string | null;
  setExpandedSession: (id: string | null) => void;
  tr: ReturnType<typeof useTranslations>;
  t: ReturnType<typeof useTranslations>;
  night: boolean;
}) {
  if (sessions.length === 0) {
    return (
      <div className="bg-surface rounded-2xl border border-border-card shadow-card p-12 text-center">
        <p className="text-text-secondary">{tr("noResults")}</p>
      </div>
    );
  }

  const evaluable = sessions.filter((s) => s.is_evaluable);
  const nonEvaluable = sessions.filter((s) => !s.is_evaluable);

  return (
    <div className="space-y-6">
      <SessionList
        sessions={evaluable}
        expandedSession={expandedSession}
        setExpandedSession={setExpandedSession}
        tr={tr}
        t={t}
        night={night}
      />

      {nonEvaluable.length > 0 && (
        <div className="space-y-3">
          <div
            className={clsx(
              "border rounded-xl p-4",
              night
                ? "bg-amber-400/10 border-amber-400/30"
                : "bg-amber-50 border-amber-200"
            )}
          >
            <h3 className={clsx("font-semibold", night ? "text-amber-200" : "text-amber-900")}>
              {t("evaluability.nonEvaluableSection")} ({nonEvaluable.length})
            </h3>
            <p className={clsx("text-sm mt-1", night ? "text-amber-300/80" : "text-amber-800")}>
              {t("evaluability.nonEvaluableHint")}
            </p>
          </div>
          <SessionList
            sessions={nonEvaluable}
            expandedSession={expandedSession}
            setExpandedSession={setExpandedSession}
            tr={tr}
            t={t}
            night={night}
            muted
          />
        </div>
      )}
    </div>
  );
}

function SessionList({
  sessions,
  expandedSession,
  setExpandedSession,
  tr,
  t,
  night,
  muted = false,
}: {
  sessions: SessionResult[];
  expandedSession: string | null;
  setExpandedSession: (id: string | null) => void;
  tr: ReturnType<typeof useTranslations>;
  t: ReturnType<typeof useTranslations>;
  night: boolean;
  muted?: boolean;
}) {
  if (sessions.length === 0) return null;

  return (
    <div className="space-y-3">
      {sessions.map((s) => (
        <div
          key={s.session_id}
          className={clsx(
            "rounded-xl border shadow-card",
            muted
              ? night
                ? "bg-white/[0.03] border-white/10"
                : "bg-gray-50 border-gray-200"
              : "bg-surface border-border-card"
          )}
        >
          <button
            onClick={() =>
              setExpandedSession(
                expandedSession === s.session_id ? null : s.session_id
              )
            }
            aria-expanded={expandedSession === s.session_id}
            aria-controls={
              expandedSession === s.session_id
                ? `session-panel-${s.session_id}`
                : undefined
            }
            className="w-full p-5 flex items-center justify-between text-left"
          >
            <div className="flex items-center gap-4 flex-wrap">
              <span
                className={clsx(
                  "px-2 py-0.5 rounded-full text-xs font-medium",
                  s.is_completed
                    ? night
                      ? "bg-emerald-400/15 text-emerald-300"
                      : "bg-green-100 text-green-700"
                    : night
                      ? "bg-yellow-400/15 text-yellow-300"
                      : "bg-yellow-100 text-yellow-700"
                )}
              >
                {s.is_completed ? tr("completed") : tr("inProgress")}
              </span>
              {s.is_simulated === true && (
                <span
                  className={clsx(
                    "px-2 py-0.5 rounded-full text-xs font-medium",
                    night ? "bg-violet-400/15 text-violet-300" : "bg-violet-100 text-violet-700"
                  )}
                >
                  {tr("simulated")}
                </span>
              )}
              <span className="text-sm text-text-secondary">
                {s.started_at
                  ? new Date(s.started_at).toLocaleString("cs-CZ")
                  : ""}
              </span>
              <span className="text-sm text-text-secondary">
                {s.n_meaningful_responses}/{s.total_assigned} {t("evaluability.meaningfulShort")}
              </span>
              <span className="text-sm">
                <span className="text-text-secondary">θ:</span>{" "}
                <strong className="text-text-primary">{s.theta.toFixed(2)}</strong>
              </span>
              <span className="text-sm">
                <span className="text-text-secondary">{t("descriptive.scoreContent")}:</span>{" "}
                <strong className="text-text-primary">{s.base_score.toFixed(2)}</strong>
              </span>
              <span className="text-sm">
                <span className="text-text-secondary">{t("descriptive.scoreEngagement")}:</span>{" "}
                <strong className="text-text-primary">{s.engagement_score.toFixed(2)}</strong>
              </span>
            </div>
            {expandedSession === s.session_id ? (
              <ChevronUp className="w-4 h-4 text-text-secondary" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-4 h-4 text-text-secondary" aria-hidden="true" />
            )}
          </button>

          {expandedSession === s.session_id && (
            <div id={`session-panel-${s.session_id}`} className="px-5 pb-5">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border-card">
                    <th className="text-left py-2 text-text-secondary font-medium">
                      {t("sessionTable.question")}
                    </th>
                    <th className="text-left py-2 text-text-secondary font-medium">
                      {tr("response")}
                    </th>
                    <th className="text-left py-2 text-text-secondary font-medium">
                      {t("sessionTable.input")}
                    </th>
                    <th className="text-left py-2 text-text-secondary font-medium">
                      {tr("certainty")}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {s.answers.map((a) => (
                    <tr
                      key={a.question_id}
                      className={clsx("border-b", night ? "border-white/5" : "border-gray-50")}
                    >
                      <td className="py-2 text-text-primary">
                        {a.question_text}
                      </td>
                      <td className="py-2">
                        <span
                          className={clsx(
                            "px-2 py-0.5 rounded text-xs font-medium",
                            a.response === "yes" &&
                              (night ? "bg-emerald-400/15 text-emerald-300" : "bg-green-100 text-green-700"),
                            a.response === "no" &&
                              (night ? "bg-red-400/15 text-red-300" : "bg-red-100 text-red-700"),
                            a.response === "dk" &&
                              (night ? "bg-blue-400/15 text-blue-300" : "bg-blue-100 text-blue-700")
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
                        {a.input_method === "swipe"
                          ? t("sessionTable.inputSwipe")
                          : a.input_method === "button"
                          ? t("sessionTable.inputButton")
                          : "-"}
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
  );
}

/* =========================================
   Helper Components
   ========================================= */

function StatCard({
  label,
  value,
  accent,
  tooltip,
}: {
  label: string;
  value: string | number;
  accent?: string;
  tooltip?: string;
}) {
  return (
    <div className="bg-surface rounded-xl p-5 border border-border-card shadow-card">
      <p className="text-text-secondary text-sm flex items-center">
        {label}
        {tooltip && <InfoTooltip text={tooltip} size={12} />}
      </p>
      <p className={clsx("text-2xl font-bold mt-1", accent || "text-text-primary")}>{value}</p>
    </div>
  );
}

function StatRow({ label, value }: { label: string; value: string | number }) {
  return (
    <>
      <span className="text-text-secondary">{label}</span>
      <span className="font-medium text-text-primary text-right">{value}</span>
    </>
  );
}

function CertaintyBadge({ value, night }: { value: number; night: boolean }) {
  const pct = value * 100;
  const color =
    pct >= 70
      ? night ? "text-emerald-300 bg-emerald-400/15" : "text-green-600 bg-green-50"
      : pct >= 40
      ? night ? "text-yellow-300 bg-yellow-400/15" : "text-yellow-600 bg-yellow-50"
      : night ? "text-red-300 bg-red-400/15" : "text-red-600 bg-red-50";
  return (
    <span className={clsx("px-1.5 py-0.5 rounded text-xs font-medium", color)}>
      {pct.toFixed(0)}%
    </span>
  );
}

function DifficultyBadge({ value, night }: { value: number; night: boolean }) {
  const color =
    value >= 0.8
      ? night ? "text-emerald-300 bg-emerald-400/15" : "text-green-600 bg-green-50"
      : value >= 0.3
      ? night ? "text-yellow-300 bg-yellow-400/15" : "text-yellow-600 bg-yellow-50"
      : night ? "text-red-300 bg-red-400/15" : "text-red-600 bg-red-50";
  return (
    <span className={clsx("px-1.5 py-0.5 rounded text-xs font-medium", color)}>
      {value.toFixed(2)}
    </span>
  );
}

function CorrelationBadge({ value, night }: { value: number; night: boolean }) {
  const color =
    value >= 0.3
      ? night ? "text-emerald-300 bg-emerald-400/15" : "text-green-600 bg-green-50"
      : value >= 0.15
      ? night ? "text-yellow-300 bg-yellow-400/15" : "text-yellow-600 bg-yellow-50"
      : night ? "text-red-300 bg-red-400/15" : "text-red-600 bg-red-50";
  return (
    <span className={clsx("px-1.5 py-0.5 rounded text-xs font-medium", color)}>
      {value.toFixed(3)}
    </span>
  );
}
