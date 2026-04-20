"use client";

import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle, RotateCcw } from "lucide-react";

export default function DonePage() {
  const t = useTranslations("respondent");
  const params = useParams();
  const router = useRouter();
  const token = params.token as string;
  const locale = params.locale as string;

  const handleStartAgain = () => {
    sessionStorage.removeItem("session_token");
    sessionStorage.removeItem("questionnaire_title");
    sessionStorage.removeItem("total_questions");
    router.push(`/${locale}/q/${token}`);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: "spring", stiffness: 200, damping: 20 }}
        className="bg-white rounded-3xl shadow-lg p-12 max-w-md text-center"
      >
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.2, type: "spring", stiffness: 200 }}
        >
          <CheckCircle className="w-20 h-20 text-accent mx-auto mb-6" />
        </motion.div>

        <h1 className="text-3xl font-bold text-text-primary mb-3">
          {t("thankYou")}
        </h1>
        <p className="text-text-secondary text-lg mb-2">{t("completed")}</p>
        <p className="text-text-secondary mb-8">{t("yourAnswers")}</p>

        <motion.button
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          onClick={handleStartAgain}
          className="inline-flex items-center gap-2 px-6 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors shadow-card hover:shadow-card-hover"
        >
          <RotateCcw className="w-4 h-4" />
          {t("startAgain")}
        </motion.button>
      </motion.div>
    </div>
  );
}
