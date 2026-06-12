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

export type SwipeTheme =
  | "night"
  | "minimal"
  | "pastel"
  | "hybrid"
  | "solid"
  | "sunset";

// Vizuální varianty karty pro porovnání design směrů
const CARD_THEMES: Record<
  SwipeTheme,
  {
    card: string;
    chip: string;
    question: string;
    hint: string;
    arrows?: { no: string; dk: string; yes: string };
  }
> = {
  night: {
    card: "bg-white/[0.06] backdrop-blur-md rounded-3xl border border-white/10 night-card-shadow",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-400/90 font-semibold",
    question: "text-2xl font-semibold tracking-tight text-zinc-100",
    hint: "text-zinc-400",
    arrows: {
      no: "text-red-400",
      dk: "text-sky-400",
      yes: "text-emerald-400",
    },
  },
  minimal: {
    card: "bg-white rounded-3xl border border-zinc-200 shadow-[0_1px_2px_rgba(0,0,0,0.04),0_8px_24px_rgba(0,0,0,0.05)]",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-zinc-400 font-medium",
    question: "text-2xl font-semibold tracking-tight text-zinc-900",
    hint: "text-zinc-400",
  },
  pastel: {
    card: "bg-white/75 backdrop-blur-xl rounded-[2rem] border border-white/70 shadow-[0_12px_40px_rgba(124,58,237,0.12)]",
    chip: "inline-block px-3 py-1 rounded-full bg-violet-100 text-violet-600 text-xs font-medium",
    question: "text-2xl font-semibold tracking-tight text-zinc-800",
    hint: "text-zinc-500",
  },
  hybrid: {
    card: "bg-white/85 backdrop-blur-xl rounded-[2rem] border border-white/80 shadow-[0_14px_44px_rgba(217,119,6,0.12)]",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-600/90 font-semibold",
    question: "text-2xl font-semibold tracking-tight text-zinc-900",
    hint: "text-zinc-400",
  },
  solid: {
    card: "bg-white rounded-3xl border border-amber-900/10 shadow-[0_8px_30px_rgba(120,80,20,0.08)]",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-600/90 font-semibold",
    question: "text-2xl font-semibold tracking-tight text-zinc-900",
    hint: "text-zinc-400",
  },
  sunset: {
    card: "bg-white/85 backdrop-blur-xl rounded-[2rem] border border-white/80 shadow-[0_14px_44px_rgba(180,90,30,0.18)]",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-600/90 font-semibold",
    question: "text-2xl font-semibold tracking-tight text-zinc-900",
    hint: "text-zinc-500",
  },
};

interface SwipeCardProps {
  questionText: string;
  questionNumber: number;
  totalQuestions: number | null;
  onSwipe: (
    direction: "yes" | "no" | "dk",
    distance: number | null,
    velocity: number | null,
    inputMethod: "swipe" | "button"
  ) => void;
  theme?: SwipeTheme;
}

export default function SwipeCard({
  questionText,
  questionNumber,
  totalQuestions,
  onSwipe,
  theme = "hybrid",
}: SwipeCardProps) {
  const ct = CARD_THEMES[theme];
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
      onSwipe("dk", normDist, normVel, "swipe");
      return;
    }

    // Check swipe right (yes)
    if (offset.x > SWIPE_THRESHOLD) {
      onSwipe("yes", normalizedDistance, normalizedVelocity, "swipe");
      return;
    }

    // Check swipe left (no)
    if (offset.x < -SWIPE_THRESHOLD) {
      onSwipe("no", normalizedDistance, normalizedVelocity, "swipe");
      return;
    }

    // Not enough - snap back (handled by drag constraints animation)
  };

  return (
    <div className="relative h-full w-full">
      {/* Background tint */}
      <motion.div
        className="absolute inset-0 rounded-3xl -z-10"
        style={{ backgroundColor: bgColor }}
      />

      <motion.div
        className={`h-full flex flex-col ${ct.card} p-8 cursor-grab active:cursor-grabbing touch-none select-none`}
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
          <span className={ct.chip}>
            {t("questionOf", {
              current: questionNumber,
              total: totalQuestions || "?",
            })}
          </span>
        </div>

        {/* Question text */}
        <div className="flex-1 flex items-center justify-center">
          <p className={`${ct.question} text-center leading-snug`}>
            {questionText}
          </p>
        </div>

        {/* Hint */}
        <div className="mt-6 text-center">
          <p className={`text-xs ${ct.hint}`}>{t("hint")}</p>
          <div className="flex justify-center gap-6 mt-3 text-xs">
            <span className={ct.arrows?.no ?? "text-red-500"}>&larr; {t("no")}</span>
            <span className={ct.arrows?.dk ?? "text-sky-500"}>&uarr; {t("dk")}</span>
            <span className={ct.arrows?.yes ?? "text-emerald-600"}>{t("yes")} &rarr;</span>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
