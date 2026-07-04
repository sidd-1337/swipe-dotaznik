"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { motion } from "framer-motion";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { Questionnaire } from "@/types";
import {
  Plus,
  ClipboardList,
  Eye,
  Edit,
  Settings,
  Trash2,
  Link as LinkIcon,
  BarChart3,
  TrendingUp,
  Check,
  QrCode,
} from "lucide-react";
import PageTransition from "@/components/ui/PageTransition";
import EmptyState from "@/components/ui/EmptyState";
import IconButton from "@/components/ui/IconButton";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import QrCodeDialog from "@/components/ui/QrCodeDialog";
import { CardSkeleton, StatCardSkeleton } from "@/components/ui/Skeleton";
import { useAdminTheme } from "@/lib/adminTheme";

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
  const { theme } = useAdminTheme();
  const night = theme === "night";
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Questionnaire | null>(null);
  const [qrTarget, setQrTarget] = useState<Questionnaire | null>(null);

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

  // Sdílené třídy karet podle režimu
  const cardClass = night
    ? "bg-white/[0.06] backdrop-blur-md border border-white/10 night-card-shadow"
    : "bg-white border border-border-card shadow-card";
  const headingClass = night ? "text-zinc-100" : "text-text-primary";
  const secondaryClass = night ? "text-zinc-400" : "text-text-secondary";

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div className="space-y-2">
            <div className={clsx("h-7 w-48 rounded-md animate-pulse", night ? "bg-white/10" : "bg-slate-300/70")} />
            <div className={clsx("h-4 w-72 rounded-md animate-pulse", night ? "bg-white/10" : "bg-slate-300/70")} />
          </div>
          <div className={clsx("h-11 w-44 rounded-xl animate-pulse", night ? "bg-white/10" : "bg-slate-300/70")} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
          <StatCardSkeleton theme={theme} />
        </div>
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
            onClick={() => { setError(null); setLoading(true); loadQuestionnaires(); }}
            className={clsx(
              "px-4 py-2 btn-warm text-white rounded-lg text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2",
              night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]"
            )}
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
            <h1 className={clsx("text-2xl font-bold tracking-tight", headingClass)}>
              {t("questionnaires")}
            </h1>
            <p className={clsx("mt-1", secondaryClass)}>
              Spravujte své dotazníky a sledujte výsledky
            </p>
          </div>
          <button
            type="button"
            onClick={() => router.push(`/${locale}/admin/questionnaires/new`)}
            className={clsx(
              "self-start sm:self-auto flex items-center gap-2 px-5 py-3 btn-warm text-white font-semibold rounded-xl shadow-card hover:shadow-card-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2",
              night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]"
            )}
          >
            <Plus className="w-5 h-5" />
            {t("newQuestionnaire")}
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <div className={clsx("rounded-xl p-5", cardClass)}>
            <p className={clsx("text-sm", secondaryClass)}>{t("totalQuestionnaires")}</p>
            <p className={clsx("text-3xl font-bold mt-1", headingClass)}>
              {questionnaires.length}
            </p>
          </div>
          <div className={clsx("rounded-xl p-5", cardClass)}>
            <p className={clsx("text-sm", secondaryClass)}>{t("activeQuestionnaires")}</p>
            <p className={clsx("text-3xl font-bold mt-1", night ? "text-amber-300" : "text-primary")}>{activeCount}</p>
          </div>
          <div className={clsx("rounded-xl p-5", cardClass)}>
            <p className={clsx("text-sm", secondaryClass)}>{t("totalResponses")}</p>
            <p className={clsx("text-3xl font-bold mt-1", headingClass)}>
              {totalResponses}
            </p>
          </div>
        </div>

        {questionnaires.length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title={t("noQuestionnaires")}
            description={t("createFirst")}
            theme={theme}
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
                className={clsx("rounded-xl p-6 transition-shadow", cardClass, !night && "hover:shadow-card-hover")}
              >
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 flex-wrap">
                      <h3 className={clsx("text-lg font-semibold", headingClass)}>
                        {q.title}
                      </h3>
                      <span
                        className={clsx(
                          "px-2 py-0.5 rounded-full text-xs font-medium",
                          q.is_active
                            ? night
                              ? "bg-emerald-400/15 text-emerald-300"
                              : "bg-emerald-100 text-emerald-700"
                            : night
                              ? "bg-white/10 text-zinc-400"
                              : "bg-slate-100 text-slate-500"
                        )}
                      >
                        {q.is_active ? tc("active") : tc("inactive")}
                      </span>
                      <span
                        className={clsx(
                          "px-2 py-0.5 rounded-full text-xs font-medium",
                          night
                            ? "bg-amber-400/15 text-amber-300"
                            : "bg-primary-light text-primary-hover"
                        )}
                      >
                        {q.is_adaptive ? t("adaptive") : t("sequential")}
                      </span>
                    </div>
                    {q.description && (
                      <p className={clsx("text-sm mt-1", secondaryClass)}>
                        {q.description}
                      </p>
                    )}
                    <div className={clsx("flex items-center gap-4 mt-3 text-sm", secondaryClass)}>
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
                        className={clsx(
                          "p-2 rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
                          night
                            ? "text-zinc-400 hover:bg-white/10 hover:text-zinc-100 focus-visible:ring-amber-400 focus-visible:ring-offset-[#16151f]"
                            : "hover:bg-slate-100 text-text-secondary focus-visible:ring-amber-500 focus-visible:ring-offset-white"
                        )}
                      >
                        {copiedId === q.id ? (
                          <Check className={clsx("w-4 h-4", night ? "text-emerald-400" : "text-emerald-600")} />
                        ) : (
                          <LinkIcon className="w-4 h-4" />
                        )}
                      </button>
                      <span className="pointer-events-none absolute -top-8 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-900 px-2 py-1 text-xs font-medium text-white opacity-0 group-hover:opacity-100 transition-opacity z-50 shadow-lg">
                        {copiedId === q.id ? tc("copied") : t("copyLink")}
                      </span>
                    </div>
                    <IconButton
                      icon={QrCode}
                      label={t("qrCode")}
                      theme={theme}
                      onClick={() => setQrTarget(q)}
                    />
                    <IconButton
                      icon={Settings}
                      label={t("editSettings")}
                      theme={theme}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/edit`)
                      }
                    />
                    <IconButton
                      icon={Edit}
                      label={t("editQuestions")}
                      theme={theme}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/questions`)
                      }
                    />
                    <IconButton
                      icon={BarChart3}
                      label={t("results")}
                      theme={theme}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/results`)
                      }
                    />
                    <IconButton
                      icon={TrendingUp}
                      label="Analýza"
                      theme={theme}
                      onClick={() =>
                        router.push(`/${locale}/admin/questionnaires/${q.id}/analytics`)
                      }
                    />
                    <IconButton
                      icon={Eye}
                      label={t("preview")}
                      theme={theme}
                      onClick={() => q.share_token && window.open(`/${locale}/q/${q.share_token}`, "_blank")}
                    />
                    <IconButton
                      icon={Trash2}
                      label={tc("delete")}
                      variant="danger"
                      theme={theme}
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
        theme={theme}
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

      <QrCodeDialog
        open={!!qrTarget}
        url={
          qrTarget
            ? `${window.location.origin}/${locale}/q/${qrTarget.share_token}`
            : ""
        }
        questionnaireTitle={qrTarget?.title ?? ""}
        theme={theme}
        onClose={() => setQrTarget(null)}
        onCopy={() => qrTarget && handleCopyLink(qrTarget)}
      />
    </PageTransition>
  );
}
