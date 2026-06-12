"use client";

import { useEffect, useState, useCallback } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import type { NextQuestionResponse, AnswerSubmit } from "@/types";
import SwipeCard, { type SwipeTheme } from "@/components/swipe/SwipeCard";
import SwipeTutorial from "@/components/swipe/SwipeTutorial";
import { AnimatePresence } from "framer-motion";

// Dočasný přepínač design směrů pro porovnání (?theme=night|minimal|pastel)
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
  night: {
    page: "night-bg",
    track: "bg-white/10",
    fill: "progress-warm",
    btn: "bg-white/10 backdrop-blur-md border border-white/15 shadow-md hover:bg-white/20",
    iconNo: "text-red-400",
    iconDk: "text-sky-400",
    iconYes: "text-emerald-400",
  },
  minimal: {
    page: "bg-[#fafaf9]",
    track: "bg-zinc-200",
    fill: "bg-violet-600",
    btn: "bg-white border border-zinc-200 shadow-sm hover:border-zinc-300 hover:bg-zinc-50",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
  pastel: {
    page: "pastel-bg",
    track: "bg-white/70",
    fill: "progress-gradient",
    btn: "bg-white/70 backdrop-blur border border-white/80 shadow-md hover:bg-white",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
  hybrid: {
    page: "sunrise-bg",
    track: "bg-amber-900/10",
    fill: "progress-warm",
    btn: "bg-white/60 backdrop-blur-md border border-white/80 shadow-md hover:bg-white/90",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
  solid: {
    page: "bg-[#f6f1e9]",
    track: "bg-amber-900/10",
    fill: "progress-warm",
    btn: "bg-white border border-amber-900/10 shadow-sm hover:bg-amber-50",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
  sunset: {
    page: "sunset-bg",
    track: "bg-white/50",
    fill: "progress-warm",
    btn: "bg-white/60 backdrop-blur-md border border-white/80 shadow-md hover:bg-white/90",
    iconNo: "text-red-500",
    iconDk: "text-sky-600",
    iconYes: "text-emerald-600",
  },
};

export default function SwipePage() {
  const t = useTranslations("swipe");
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();
  const token = params.token as string;
  const locale = params.locale as string;
  const themeParam = searchParams.get("theme");
  const theme: SwipeTheme =
    themeParam === "minimal" ||
    themeParam === "pastel" ||
    themeParam === "night" ||
    themeParam === "solid" ||
    themeParam === "sunset"
      ? themeParam
      : "hybrid";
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

  // Read session token after mount (sessionStorage is unavailable during SSR)
  useEffect(() => {
    setSessionToken(sessionStorage.getItem("session_token"));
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
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Nepodařilo se načíst otázku. Zkuste obnovit stránku."
      );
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
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Nepodařilo se odeslat odpověď. Zkuste to znovu."
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (error) {
    return (
      <div className="min-h-[100svh] flex items-center justify-center bg-background p-4">
        <div className="max-w-sm w-full rounded-lg border border-red-200 bg-red-50 p-6 text-center">
          <p className="text-red-700 font-medium mb-4">{error}</p>
          <button
            className="px-4 py-2 rounded bg-primary text-white text-sm"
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
      <div className="min-h-[100svh] flex items-center justify-center bg-background">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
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
      {/* Swipe Tutorial Overlay */}
      <AnimatePresence>
        {showTutorial && <SwipeTutorial onDismiss={dismissTutorial} />}
      </AnimatePresence>

      {/* Progress bar */}
      <div className="w-full max-w-sm mb-4 shrink-0">
        <div className={`h-1.5 ${env.track} rounded-full overflow-hidden`}>
          <div
            className={`h-full ${env.fill} rounded-full transition-all duration-500`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Swipe Card — výška: co se vejde do viewportu, max 512px (portrait 3:4 pro max-w-sm) */}
      <div className="w-full max-w-sm h-[min(calc(100svh-8rem),512px)]">
        <AnimatePresence mode="wait">
          <SwipeCard
            key={currentQuestion.question_id}
            questionText={currentQuestion.text}
            questionNumber={currentQuestion.question_number}
            totalQuestions={currentQuestion.total_questions}
            onSwipe={handleSwipe}
            theme={theme}
          />
        </AnimatePresence>
      </div>

      {/* Fallback tlačítka — shrink-0, vždy viditelná */}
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
        <button
          onClick={() => handleSwipe("dk", null, null, "button")}
          disabled={submitting}
          aria-label={t("dk")}
          className={`w-12 h-12 rounded-full ${env.btn} ${env.iconDk} flex items-center justify-center transition-colors self-center disabled:opacity-50`}
        >
          <span className="font-bold text-lg">?</span>
        </button>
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
