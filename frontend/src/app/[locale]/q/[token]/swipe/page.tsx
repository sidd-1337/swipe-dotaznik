"use client";

import { useEffect, useState, useCallback } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { NextQuestionResponse, AnswerSubmit } from "@/types";
import SwipeCard, { type SwipeTheme } from "@/components/swipe/SwipeCard";
import SwipeTutorial from "@/components/swipe/SwipeTutorial";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { useRespondentTheme } from "@/lib/useRespondentTheme";
import { AnimatePresence } from "framer-motion";

// Prostředí obrazovky podle režimu: solid je denní, night je noční
const ENV_THEMES: Record<
  SwipeTheme,
  {
    page: string;
    track: string;
    fill: string;
    btn: string;
    iconNo: string;
    iconDk: string;
    iconYes: string;
  }
> = {
  solid: {
    page: "bg-[#f6f1e9]",
    track: "bg-amber-900/10",
    fill: "progress-warm",
    btn: "bg-white border border-amber-900/10 shadow-sm hover:bg-amber-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2 focus-visible:ring-offset-[#f6f1e9]",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
  night: {
    page: "night-bg",
    track: "bg-white/10",
    fill: "progress-warm",
    btn: "bg-white/10 backdrop-blur-md border border-white/15 shadow-md hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0b0b12]",
    iconNo: "text-red-400",
    iconDk: "text-sky-400",
    iconYes: "text-emerald-400",
  },
};

export default function SwipePage() {
  const t = useTranslations("swipe");
  const router = useRouter();
  const params = useParams();
  const token = params.token as string;
  const locale = params.locale as string;
  const { theme, toggleTheme } = useRespondentTheme();
  const env = ENV_THEMES[theme];

  const [currentQuestion, setCurrentQuestion] =
    useState<NextQuestionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [showTutorial, setShowTutorial] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Show tutorial on first visit
  useEffect(() => {
    if (typeof window !== "undefined") {
      const seen = sessionStorage.getItem("swipe_tutorial_seen");
      if (!seen) {
        setShowTutorial(true);
      }
    }
  }, []);

  const [sessionToken, setSessionToken] = useState<string | null>(null);
  const [sessionChecked, setSessionChecked] = useState(false);
  const [allowDk, setAllowDk] = useState(true);

  // Read session token after mount (sessionStorage is unavailable during SSR)
  useEffect(() => {
    setSessionToken(sessionStorage.getItem("session_token"));
    setAllowDk(sessionStorage.getItem("allow_dk") !== "false");
    setSessionChecked(true);
  }, []);

  const loadNextQuestion = useCallback(async () => {
    if (!sessionToken) return;
    setLoading(true);
    try {
      const data = await api.get<NextQuestionResponse>(
        `/respond/${token}/next?session_token=${sessionToken}`
      );
      if (data.completed) {
        router.push(`/${locale}/q/${token}/done`);
        return;
      }
      setCurrentQuestion(data);
    } catch {
      // Respondentovi vždy česká hláška; err.message nese anglický backend
      // detail (např. "Session not found"), který sem nepatří.
      setError("Nepodařilo se načíst otázku. Zkuste obnovit stránku.");
    } finally {
      setLoading(false);
    }
  }, [token, sessionToken, router, locale]);

  useEffect(() => {
    if (!sessionChecked) return;
    if (!sessionToken) {
      router.push(`/${locale}/q/${token}`);
      return;
    }
    loadNextQuestion();
  }, [sessionChecked, sessionToken, token, router, locale, loadNextQuestion]);

  const handleSwipe = async (
    direction: "yes" | "no" | "dk",
    distance: number | null,
    velocity: number | null,
    inputMethod: "swipe" | "button"
  ) => {
    if (!currentQuestion || submitting) return;
    if (!allowDk && direction === "dk") return; // DK u tohoto dotazníku vypnuto
    setSubmitting(true);

    try {
      const answer: AnswerSubmit = {
        question_id: currentQuestion.question_id,
        response: direction,
        swipe_distance: distance,
        swipe_velocity: velocity,
        input_method: inputMethod,
      };

      await api.post(
        `/respond/${token}/answer?session_token=${sessionToken}`,
        answer
      );

      if (currentQuestion.is_last) {
        router.push(`/${locale}/q/${token}/done`);
      } else {
        await loadNextQuestion();
      }
    } catch {
      // Respondentovi vždy česká hláška, ne anglický backend detail.
      setError("Nepodařilo se odeslat odpověď. Zkuste to znovu.");
    } finally {
      setSubmitting(false);
    }
  };

  if (error) {
    return (
      <div className={`min-h-[100svh] flex items-center justify-center ${env.page} p-4`}>
        <ThemeToggle theme={theme} onToggle={toggleTheme} />
        <div
          role="alert"
          className={`max-w-sm w-full rounded-lg border p-6 text-center ${
            theme === "night"
              ? "border-red-500/30 bg-red-500/10"
              : "border-red-200 bg-red-50"
          }`}
        >
          <p
            className={`font-medium mb-4 ${
              theme === "night" ? "text-red-300" : "text-red-700"
            }`}
          >
            {error}
          </p>
          <button
            className={`px-4 py-2 rounded btn-warm text-white text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
              theme === "night"
                ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
            }`}
            onClick={() => { setError(null); loadNextQuestion(); }}
          >
            Zkusit znovu
          </button>
        </div>
      </div>
    );
  }

  if (loading || !currentQuestion) {
    return (
      <div className={`min-h-[100svh] flex items-center justify-center ${env.page}`}>
        <div
          className={`animate-spin rounded-full h-8 w-8 border-b-2 ${
            theme === "night" ? "border-amber-400" : "border-amber-500"
          }`}
        />
      </div>
    );
  }

  const progress =
    currentQuestion.total_questions
      ? (currentQuestion.question_number / currentQuestion.total_questions) * 100
      : 0;

  const dismissTutorial = () => {
    setShowTutorial(false);
    sessionStorage.setItem("swipe_tutorial_seen", "1");
  };

  return (
    <div className={`h-[100svh] ${env.page} flex flex-col items-center justify-center p-4`}>
      {/* Perzistentní live region oznámí čtečce text nové otázky.
          Musí být mimo SwipeCard i AnimatePresence, jinak by se při výměně
          otázky odmountovala a oznámení by se nespustilo. */}
      <div className="sr-only" role="status" aria-live="polite">
        {currentQuestion.text}
      </div>

      {/* Swipe Tutorial Overlay */}
      <AnimatePresence>
        {showTutorial && (
          <SwipeTutorial theme={theme} onDismiss={dismissTutorial} allowDk={allowDk} />
        )}
      </AnimatePresence>

      {/* Progress bar + inline přepínač režimu; přepínač je součást layoutu,
          aby se na nízkých viewportech (mobilní Safari) nepřekrýval s kartou */}
      <div className="w-full max-w-sm mb-4 shrink-0 flex items-center gap-3">
        <div className={`flex-1 h-1.5 ${env.track} rounded-full overflow-hidden`}>
          <div
            className={`h-full ${env.fill} rounded-full transition-all duration-500`}
            style={{ width: `${progress}%` }}
          />
        </div>
        <ThemeToggle theme={theme} onToggle={toggleTheme} inline />
      </div>

      {/* Swipe Card, výška: co se vejde do viewportu, max 512px (portrait 3:4 pro max-w-sm);
          10rem = vyšší hlavička s inline přepínačem + tlačítka dole */}
      <div className="w-full max-w-sm h-[min(calc(100svh-10rem),512px)]">
        <AnimatePresence mode="wait">
          <SwipeCard
            key={currentQuestion.question_id}
            questionText={currentQuestion.text}
            questionNumber={currentQuestion.question_number}
            totalQuestions={currentQuestion.total_questions}
            onSwipe={handleSwipe}
            theme={theme}
            allowDk={allowDk}
          />
        </AnimatePresence>
      </div>

      {/* Fallback tlačítka: shrink-0, vždy viditelná */}
      <div className="shrink-0 flex justify-center gap-4 mt-5">
        <button
          onClick={() => handleSwipe("no", null, null, "button")}
          disabled={submitting}
          aria-label={t("no")}
          className={`w-14 h-14 rounded-full ${env.btn} ${env.iconNo} flex items-center justify-center transition-colors disabled:opacity-50`}
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
        {allowDk && (
          <button
            onClick={() => handleSwipe("dk", null, null, "button")}
            disabled={submitting}
            aria-label={t("dk")}
            className={`w-12 h-12 rounded-full ${env.btn} ${env.iconDk} flex items-center justify-center transition-colors self-center disabled:opacity-50`}
          >
            <span className="font-bold text-lg">?</span>
          </button>
        )}
        <button
          onClick={() => handleSwipe("yes", null, null, "button")}
          disabled={submitting}
          aria-label={t("yes")}
          className={`w-14 h-14 rounded-full ${env.btn} ${env.iconYes} flex items-center justify-center transition-colors disabled:opacity-50`}
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
