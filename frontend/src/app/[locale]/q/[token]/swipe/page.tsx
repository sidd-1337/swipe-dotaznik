"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { NextQuestionResponse, AnswerSubmit } from "@/types";
import SwipeCard from "@/components/swipe/SwipeCard";
import SwipeTutorial from "@/components/swipe/SwipeTutorial";
import { AnimatePresence } from "framer-motion";

export default function SwipePage() {
  const router = useRouter();
  const params = useParams();
  const token = params.token as string;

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

  const sessionToken =
    typeof window !== "undefined"
      ? sessionStorage.getItem("session_token")
      : null;

  const loadNextQuestion = useCallback(async () => {
    if (!sessionToken) return;
    setLoading(true);
    try {
      const data = await api.get<NextQuestionResponse>(
        `/respond/${token}/next?session_token=${sessionToken}`
      );
      if (data.completed) {
        router.push(`/cs/q/${token}/done`);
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
  }, [token, sessionToken, router]);

  useEffect(() => {
    if (!sessionToken) {
      router.push(`/cs/q/${token}`);
      return;
    }
    loadNextQuestion();
  }, [sessionToken, token, router, loadNextQuestion]);

  const handleSwipe = async (
    direction: "yes" | "no" | "unknown",
    distance: number,
    velocity: number
  ) => {
    if (!currentQuestion || submitting) return;
    setSubmitting(true);

    try {
      const answer: AnswerSubmit = {
        question_id: currentQuestion.question_id,
        response: direction,
        swipe_distance: distance,
        swipe_velocity: velocity,
      };

      await api.post(
        `/respond/${token}/answer?session_token=${sessionToken}`,
        answer
      );

      if (currentQuestion.is_last) {
        router.push(`/cs/q/${token}/done`);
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
      <div className="min-h-screen flex items-center justify-center bg-background p-4">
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
      <div className="min-h-screen flex items-center justify-center bg-background">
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
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-4">
      {/* Swipe Tutorial Overlay */}
      <AnimatePresence>
        {showTutorial && <SwipeTutorial onDismiss={dismissTutorial} />}
      </AnimatePresence>

      {/* Progress bar */}
      <div className="w-full max-w-sm mb-8">
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary rounded-full transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Swipe Card */}
      <AnimatePresence mode="wait">
        <SwipeCard
          key={currentQuestion.question_id}
          questionText={currentQuestion.text}
          questionNumber={currentQuestion.question_number}
          totalQuestions={currentQuestion.total_questions}
          onSwipe={handleSwipe}
        />
      </AnimatePresence>
    </div>
  );
}
