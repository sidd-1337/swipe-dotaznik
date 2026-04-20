"use client";

import { motion, useMotionValue, useTransform, PanInfo } from "framer-motion";
import { useTranslations } from "next-intl";
import {
  SWIPE_THRESHOLD,
  SWIPE_UP_THRESHOLD,
  CARD_ROTATION_FACTOR,
  MAX_CARD_ROTATION,
  SCREEN_WIDTH_ESTIMATE,
} from "@/lib/constants";

interface SwipeCardProps {
  questionText: string;
  questionNumber: number;
  totalQuestions: number | null;
  onSwipe: (
    direction: "yes" | "no" | "dk",
    distance: number,
    velocity: number
  ) => void;
}

export default function SwipeCard({
  questionText,
  questionNumber,
  totalQuestions,
  onSwipe,
}: SwipeCardProps) {
  const t = useTranslations("swipe");
  const x = useMotionValue(0);
  const y = useMotionValue(0);

  const rotate = useTransform(
    x,
    [-300, 0, 300],
    [-MAX_CARD_ROTATION, 0, MAX_CARD_ROTATION]
  );

  // Overlay opacities
  const yesOpacity = useTransform(x, [0, SWIPE_THRESHOLD], [0, 1]);
  const noOpacity = useTransform(x, [-SWIPE_THRESHOLD, 0], [1, 0]);
  const unknownOpacity = useTransform(
    y,
    [SWIPE_UP_THRESHOLD, 0],
    [1, 0]
  );

  // Background tint
  const bgColor = useTransform(
    x,
    [-SWIPE_THRESHOLD, 0, SWIPE_THRESHOLD],
    [
      "rgba(239, 68, 68, 0.05)",
      "rgba(255, 255, 255, 0)",
      "rgba(16, 185, 129, 0.05)",
    ]
  );

  const handleDragEnd = (
    _event: MouseEvent | TouchEvent | PointerEvent,
    info: PanInfo
  ) => {
    const { offset, velocity } = info;
    const absX = Math.abs(offset.x);
    const absY = Math.abs(offset.y);

    // Normalize distance and velocity
    const normalizedDistance = Math.min(absX / SCREEN_WIDTH_ESTIMATE, 1);
    const normalizedVelocity = Math.min(
      Math.abs(velocity.x) / 2000,
      1
    );

    // Check swipe up first (unknown)
    if (offset.y < SWIPE_UP_THRESHOLD && absY > absX) {
      const normDist = Math.min(Math.abs(offset.y) / 300, 1);
      const normVel = Math.min(Math.abs(velocity.y) / 2000, 1);
      onSwipe("dk", normDist, normVel);
      return;
    }

    // Check swipe right (yes)
    if (offset.x > SWIPE_THRESHOLD) {
      onSwipe("yes", normalizedDistance, normalizedVelocity);
      return;
    }

    // Check swipe left (no)
    if (offset.x < -SWIPE_THRESHOLD) {
      onSwipe("no", normalizedDistance, normalizedVelocity);
      return;
    }

    // Not enough - snap back (handled by drag constraints animation)
  };

  return (
    <div className="relative w-full max-w-sm mx-auto aspect-[3/4]">
      {/* Background tint */}
      <motion.div
        className="absolute inset-0 rounded-3xl -z-10"
        style={{ backgroundColor: bgColor }}
      />

      <motion.div
        className="h-full flex flex-col bg-white rounded-3xl swipe-card-shadow p-8 cursor-grab active:cursor-grabbing touch-none select-none"
        style={{ x, y, rotate }}
        drag
        dragConstraints={{ left: 0, right: 0, top: 0, bottom: 0 }}
        dragElastic={0.7}
        onDragEnd={handleDragEnd}
        whileDrag={{ scale: 1.02 }}
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.5, opacity: 0 }}
        transition={{ type: "spring", stiffness: 300, damping: 25 }}
      >
        {/* Yes overlay */}
        <motion.div
          className="absolute top-6 right-6 px-4 py-2 border-4 border-accent text-accent rounded-xl font-bold text-xl -rotate-12"
          style={{ opacity: yesOpacity }}
        >
          {t("yes")}
        </motion.div>

        {/* No overlay */}
        <motion.div
          className="absolute top-6 left-6 px-4 py-2 border-4 border-danger text-danger rounded-xl font-bold text-xl rotate-12"
          style={{ opacity: noOpacity }}
        >
          {t("no")}
        </motion.div>

        {/* Unknown overlay */}
        <motion.div
          className="absolute top-6 left-1/2 -translate-x-1/2 px-4 py-2 border-4 border-blue-500 text-blue-500 rounded-xl font-bold text-xl"
          style={{ opacity: unknownOpacity }}
        >
          {t("dk")}
        </motion.div>

        {/* Question number */}
        <div className="text-center mb-6 mt-8">
          <span className="text-sm text-text-secondary">
            {t("questionOf", {
              current: questionNumber,
              total: totalQuestions || "?",
            })}
          </span>
        </div>

        {/* Question text */}
        <div className="flex-1 flex items-center justify-center">
          <p className="text-xl font-medium text-text-primary text-center leading-relaxed">
            {questionText}
          </p>
        </div>

        {/* Hint */}
        <div className="mt-8 text-center">
          <p className="text-xs text-text-secondary">{t("hint")}</p>
          <div className="flex justify-center gap-6 mt-3 text-xs text-text-secondary">
            <span className="text-danger">&larr; {t("no")}</span>
            <span className="text-blue-500">&uarr; {t("dk")}</span>
            <span className="text-accent">{t("yes")} &rarr;</span>
          </div>
        </div>
      </motion.div>

      {/* Desktop fallback buttons */}
      <div className="flex justify-center gap-4 mt-6">
        <button
          onClick={() => onSwipe("no", 0.7, 0.5)}
          className="w-14 h-14 rounded-full bg-white border-2 border-danger text-danger flex items-center justify-center hover:bg-red-50 transition-colors swipe-card-shadow"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
        <button
          onClick={() => onSwipe("dk", 0.5, 0.5)}
          className="w-12 h-12 rounded-full bg-white border-2 border-blue-500 text-blue-500 flex items-center justify-center hover:bg-blue-50 transition-colors swipe-card-shadow self-center"
        >
          <span className="font-bold text-lg">?</span>
        </button>
        <button
          onClick={() => onSwipe("yes", 0.7, 0.5)}
          className="w-14 h-14 rounded-full bg-white border-2 border-accent text-accent flex items-center justify-center hover:bg-green-50 transition-colors swipe-card-shadow"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
