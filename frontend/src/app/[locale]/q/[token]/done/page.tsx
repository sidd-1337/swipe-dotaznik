"use client";

import { useTranslations } from "next-intl";
import { motion } from "framer-motion";
import { CheckCircle } from "lucide-react";

export default function DonePage() {
  const t = useTranslations("respondent");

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
        <p className="text-text-secondary">{t("yourAnswers")}</p>
      </motion.div>
    </div>
  );
}
