"use client";

import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import ThemeToggle from "@/components/ui/ThemeToggle";
import LanguageSwitch from "@/components/ui/LanguageSwitch";
import { useRespondentTheme } from "@/lib/useRespondentTheme";

export default function HomePage() {
  const t = useTranslations();
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const { theme, toggleTheme } = useRespondentTheme();
  const night = theme === "night";

  return (
    <div
      className={`min-h-screen flex flex-col items-center justify-center p-4 ${
        night ? "night-bg" : "bg-[#f6f1e9]"
      }`}
    >
      <ThemeToggle theme={theme} onToggle={toggleTheme} />
      <LanguageSwitch night={night} className="fixed top-4 left-4 z-40" />

      <div className="text-center space-y-6">
        <div className="w-20 h-20 btn-warm rounded-2xl flex items-center justify-center mx-auto shadow-lg">
          <svg
            className="w-10 h-10 text-white"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
            />
          </svg>
        </div>
        <h1
          className={`text-4xl font-bold tracking-tight ${
            night ? "text-zinc-100" : "text-zinc-900"
          }`}
        >
          Swipe <span className="text-warm-gradient">Dotazník</span>
        </h1>
        <p
          className={`text-lg max-w-md ${
            night ? "text-zinc-400" : "text-zinc-600"
          }`}
        >
          Moderní platforma pro dotazníky s ovládáním pomocí gest
        </p>
        <button
          onClick={() => router.push(`/${locale}/login`)}
          className={`px-8 py-3 btn-warm text-white font-semibold rounded-xl shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
            night
              ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
              : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
          }`}
        >
          {t("auth.login")}
        </button>
      </div>
    </div>
  );
}
