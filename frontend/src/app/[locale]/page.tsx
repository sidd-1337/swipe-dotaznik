"use client";

import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";

export default function HomePage() {
  const t = useTranslations();
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-background">
      <div className="text-center space-y-6">
        <div className="w-20 h-20 bg-primary rounded-2xl flex items-center justify-center mx-auto">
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
        <h1 className="text-4xl font-bold text-text-primary">Swipe Dotazník</h1>
        <p className="text-text-secondary text-lg max-w-md">
          Moderní platforma pro dotazníky s ovládáním pomocí gest
        </p>
        <button
          onClick={() => router.push(`/${locale}/login`)}
          className="px-8 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors"
        >
          {t("auth.login")}
        </button>
      </div>
    </div>
  );
}
