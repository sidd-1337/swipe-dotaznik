"use client";

import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle, RotateCcw } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { useRespondentTheme } from "@/lib/useRespondentTheme";

export default function DonePage() {
  const t = useTranslations("respondent");
  const params = useParams();
  const router = useRouter();
  const token = params.token as string;
  const locale = params.locale as string;
  const { theme, toggleTheme } = useRespondentTheme();
  const night = theme === "night";

  const handleStartAgain = () => {
    sessionStorage.removeItem("session_token");
    sessionStorage.removeItem("questionnaire_title");
    sessionStorage.removeItem("total_questions");
    router.push(`/${locale}/q/${token}`);
  };

  return (
    <div
      className={`min-h-screen flex items-center justify-center p-4 ${
        night ? "night-bg" : "bg-[#f6f1e9]"
      }`}
    >
      <ThemeToggle theme={theme} onToggle={toggleTheme} />

      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: "spring", stiffness: 200, damping: 20 }}
        className={`rounded-3xl p-12 max-w-md text-center ${
          night
            ? "bg-white/[0.06] backdrop-blur-md border border-white/10 night-card-shadow"
            : "bg-white border border-amber-900/10 shadow-[0_8px_30px_rgba(120,80,20,0.08)]"
        }`}
      >
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.2, type: "spring", stiffness: 200 }}
        >
          <CheckCircle
            className={`w-20 h-20 mx-auto mb-6 ${
              night ? "text-emerald-400" : "text-emerald-500"
            }`}
          />
        </motion.div>

        <h1
          className={`text-3xl font-bold tracking-tight mb-3 ${
            night ? "text-zinc-100" : "text-zinc-900"
          }`}
        >
          {t("thankYou")}
        </h1>
        <p className={`text-lg mb-2 ${night ? "text-zinc-400" : "text-zinc-600"}`}>
          {t("completed")}
        </p>
        <p className={`mb-8 ${night ? "text-zinc-400" : "text-zinc-600"}`}>
          {t("yourAnswers")}
        </p>

        <motion.button
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          onClick={handleStartAgain}
          className={`inline-flex items-center gap-2 px-6 py-3 btn-warm text-white font-semibold rounded-xl shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
            night
              ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
              : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
          }`}
        >
          <RotateCcw className="w-4 h-4" />
          {t("startAgain")}
        </motion.button>
      </motion.div>
    </div>
  );
}
