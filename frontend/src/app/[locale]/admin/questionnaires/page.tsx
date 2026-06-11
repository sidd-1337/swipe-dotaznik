"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { motion } from "framer-motion";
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
  Check,
} from "lucide-react";
import clsx from "clsx";
import PageTransition from "@/components/ui/PageTransition";
import EmptyState from "@/components/ui/EmptyState";
import IconButton from "@/components/ui/IconButton";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import { CardSkeleton, StatCardSkeleton } from "@/components/ui/Skeleton";

const listVariants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { staggerChildren: 0.05 } },
};

const itemVariants = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.25, ease: "easeOut" as const } },
};

export default function QuestionnairesPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Questionnaire | null>(null);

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

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    const id = deleteTarget.id;
    setDeleteTarget(null);
    try {
      await api.delete(`/questionnaires/${id}`);
      setQuestionnaires((prev) => prev.filter((q) => q.id !== id));
      toast.success("Dotazník smazán");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Smazání se nezdařilo.");
    }
  };

  const handleCopyLink = async (q: Questionnaire) => {
    const link = `${window.location.origin}/${locale}/q/${q.share_token}`;
    const fallbackCopy = () => {
      const ta = document.createElement("textarea");
      ta.value = link;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand("copy");
      document.body.removeChild(ta);
      return ok;
    };

    let copied = false;
    try {
      await navigator.clipboard.writeText(link);
      copied = true;
    } catch {
      copied = fallbackCopy();
    }

    if (copied) {
      setCopiedId(q.id);
      toast.success("Odkaz zkopírován");
      setTimeout(() => setCopiedId(null), 2000);
    } else {
      toast.error("Nepodařilo se zkopírovat odkaz");
    }
  };

  const activeCount = questionnaires.filter((q) => q.is_active).length;
  const totalResponses = questionnaires.reduce(
    (acc, q) => acc + q.session_count,
    0
  );

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div className="space-y-2">
            <div className="h-7 w-48 rounded-md bg-slate-300/70 animate-pulse" />
            <div className="h-4 w-72 rounded-md bg-slate-300/70 animate-pulse" />
          </div>
          <div className="h-11 w-44 rounded-xl bg-slate-300/70 animate-pulse" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <StatCardSkeleton />
          <StatCardSkeleton />
          <StatCardSkeleton />
        </div>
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
    <PageTransition>
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-text-primary">
              {t("questionnaires")}
            </h1>
            <p className="text-text-secondary mt-1">
              Spravujte své dotazníky a sledujte výsledky
            </p>
          </div>
          <button
            onClick={() => router.push(`/${locale}/admin/questionnaires/new`)}
            className="self-start sm:self-auto flex items-center gap-2 px-5 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors shadow-card hover:shadow-card-hover"
          >
            <Plus className="w-5 h-5" />
            {t("newQuestionnaire")}
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <div className="bg-white rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">{t("totalQuestionnaires")}</p>
            <p className="text-3xl font-bold text-text-primary mt-1">
              {questionnaires.length}
            </p>
          </div>
          <div className="bg-white rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">{t("activeQuestionnaires")}</p>
            <p className="text-3xl font-bold text-primary mt-1">{activeCount}</p>
          </div>
          <div className="bg-white rounded-xl p-5 border border-border-card shadow-card">
            <p className="text-text-secondary text-sm">{t("totalResponses")}</p>
            <p className="text-3xl font-bold text-text-primary mt-1">
              {totalResponses}
            </p>
          </div>
        </div>

        {questionnaires.length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title={t("noQuestionnaires")}
            description={t("createFirst")}
            action={{
              label: t("newQuestionnaire"),
              icon: Plus,
              onClick: () => router.push(`/${locale}/admin/questionnaires/new`),
            }}
          />
        ) : (
          <motion.div
            className="space-y-4"
            variants={listVariants}
            initial="hidden"
            animate="show"
          >
            {questionnaires.map((q) => (
              <motion.div
                key={q.id}
                variants={itemVariants}
                className="bg-white rounded-xl border border-border-card shadow-card hover:shadow-card-hover p-6 transition-shadow"
              >
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 flex-wrap">
                      <h3 className="text-lg font-semibold text-text-primary">
                        {q.title}
                      </h3>
                      <span
                        className={clsx(
                          "px-2 py-0.5 rounded-full text-xs font-medium",
                          q.is_active
                            ? "bg-emerald-100 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        )}
                      >
                        {q.is_active ? tc("active") : tc("inactive")}
                      </span>
                      <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-primary-light text-primary-hover">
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

                  <div className="flex items-center gap-1 shrink-0 flex-wrap">
                    <div className="relative group">
                      <button
                        type="button"
                        onClick={() => handleCopyLink(q)}
                        aria-label={t("copyLink")}
                        className="p-2 rounded-lg hover:bg-slate-100 transition-colors text-text-secondary"
                      >
                        {copiedId === q.id ? (
                          <Check className="w-4 h-4 text-emerald-600" />
                        ) : (
                          <LinkIcon className="w-4 h-4" />
                        )}
                      </button>
                      <span className="pointer-events-none absolute -top-8 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-900 px-2 py-1 text-xs font-medium text-white opacity-0 group-hover:opacity-100 transition-opacity z-50 shadow-lg">
                        {copiedId === q.id ? tc("copied") : t("copyLink")}
                      </span>
                    </div>
                    <IconButton
                      icon={Edit}
                      label={t("editQuestions")}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/questions`)
                      }
                    />
                    <IconButton
                      icon={BarChart3}
                      label={t("results")}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/results`)
                      }
                    />
                    <IconButton
                      icon={TrendingUp}
                      label="Analýza"
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/analytics`)
                      }
                    />
                    <IconButton
                      icon={Eye}
                      label={t("preview")}
                      onClick={() => q.share_token && window.open(`/${locale}/q/${q.share_token}`, "_blank")}
                    />
                    <IconButton
                      icon={Trash2}
                      label={tc("delete")}
                      variant="danger"
                      onClick={() => setDeleteTarget(q)}
                    />
                  </div>
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}
      </div>
      <ConfirmDialog
        open={!!deleteTarget}
        title="Smazat dotazník"
        message={
          deleteTarget
            ? `Opravdu chcete smazat dotazník „${deleteTarget.title}"? Tuto akci nelze vrátit zpět a všechny související odpovědi budou ztraceny.`
            : ""
        }
        confirmLabel="Smazat"
        variant="danger"
        onConfirm={confirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </PageTransition>
  );
}
