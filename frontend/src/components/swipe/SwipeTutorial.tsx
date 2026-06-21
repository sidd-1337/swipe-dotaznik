"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useTranslations } from "next-intl";
import type { SwipeTheme } from "@/components/swipe/SwipeCard";

interface SwipeTutorialProps {
  onDismiss: () => void;
  theme?: SwipeTheme;
  allowDk?: boolean;
}

// Vzhled tutorialu podle režimu: solid = denní, night = noční
const TUTORIAL_THEMES: Record<
  SwipeTheme,
  {
    card: string;
    chip: string;
    ghost: string;
    ghostText: string;
    demoCard: string;
    hand: string;
    text: string;
    dotActive: string;
    dotInactive: string;
    btnIdle: string;
    labelNo: string;
    labelDk: string;
    labelYes: string;
    arrowNo: string;
    arrowDk: string;
    arrowYes: string;
  }
> = {
  solid: {
    card: "bg-white rounded-3xl p-8 border border-amber-900/10 shadow-2xl relative overflow-hidden",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-700 font-semibold",
    ghost: "bg-gray-100 border-2 border-dashed border-gray-300",
    ghostText: "text-gray-400",
    demoCard: "bg-white shadow-lg border border-gray-200",
    hand: "text-gray-600",
    text: "text-zinc-600",
    dotActive: "bg-amber-500",
    dotInactive: "bg-gray-300",
    btnIdle: "bg-gray-100 hover:bg-gray-200 text-zinc-600",
    labelNo: "text-red-500",
    labelDk: "text-sky-500",
    labelYes: "text-emerald-500",
    arrowNo: "text-red-400",
    arrowDk: "text-sky-400",
    arrowYes: "text-emerald-400",
  },
  night: {
    card: "bg-white/[0.06] backdrop-blur-md rounded-3xl p-8 border border-white/10 night-card-shadow relative overflow-hidden",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-400/90 font-semibold",
    ghost: "bg-white/[0.04] border-2 border-dashed border-white/15",
    ghostText: "text-zinc-500",
    demoCard: "bg-white/10 backdrop-blur-md border border-white/15 night-card-shadow",
    hand: "text-zinc-300",
    text: "text-zinc-400",
    dotActive: "bg-amber-400",
    dotInactive: "bg-white/20",
    btnIdle: "bg-white/10 hover:bg-white/15 text-zinc-300 border border-white/10",
    labelNo: "text-red-400",
    labelDk: "text-sky-400",
    labelYes: "text-emerald-400",
    arrowNo: "text-red-400",
    arrowDk: "text-sky-400",
    arrowYes: "text-emerald-400",
  },
};

export default function SwipeTutorial({
  onDismiss,
  theme = "solid",
  allowDk = true,
}: SwipeTutorialProps) {
  const t = useTranslations("swipe");
  const tt = TUTORIAL_THEMES[theme];
  const [step, setStep] = useState(0);

  // Direction configs for each step; DK (swipe nahoru) krok jen když je povoleno
  const directions = [
    { x: 120, y: 0, label: t("yes"), color: "#10b981", arrow: "right" },
    { x: -120, y: 0, label: t("no"), color: "#ef4444", arrow: "left" },
    ...(allowDk
      ? [{ x: 0, y: -100, label: t("dk"), color: "#0ea5e9", arrow: "up" }]
      : []),
  ];
  const numSteps = directions.length;

  // Auto-advance through animation steps
  useEffect(() => {
    if (step >= numSteps) return;
    const timer = setTimeout(() => setStep((s) => s + 1), 1800);
    return () => clearTimeout(timer);
  }, [step, numSteps]);

  const current = step < numSteps ? directions[step] : null;

  return (
    <motion.div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="relative w-full max-w-sm mx-4">
        {/* Tutorial card */}
        <div className={tt.card}>
          {/* Hlavička s chipem */}
          <div className="text-center mb-2">
            <span className={tt.chip}>{t("tutorial.title")}</span>
          </div>

          {/* Animated hand + card demo */}
          <div className="relative h-52 flex items-center justify-center mb-4">
            {/* Ghost card */}
            <div
              className={`absolute w-48 h-32 rounded-2xl flex items-center justify-center ${tt.ghost}`}
            >
              <span className={`text-sm ${tt.ghostText}`}>{t("hint")}</span>
            </div>

            {/* Animated card */}
            <AnimatePresence mode="wait">
              {current && (
                <motion.div
                  key={step}
                  className={`absolute w-48 h-32 rounded-2xl flex items-center justify-center ${tt.demoCard}`}
                  initial={{ x: 0, y: 0, rotate: 0 }}
                  animate={{
                    x: current.x,
                    y: current.y,
                    rotate: current.arrow === "right" ? 8 : current.arrow === "left" ? -8 : 0,
                    opacity: [1, 1, 0.5],
                  }}
                  transition={{
                    duration: 1.2,
                    ease: "easeInOut",
                  }}
                >
                  {/* Direction label that appears during swipe */}
                  <motion.span
                    className="font-bold text-lg px-3 py-1 border-3 rounded-xl"
                    style={{ color: current.color, borderColor: current.color, borderWidth: 3 }}
                    initial={{ opacity: 0, scale: 0.5 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.3, duration: 0.3 }}
                  >
                    {current.label}
                  </motion.span>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Hand cursor icon */}
            <AnimatePresence mode="wait">
              {current && (
                <motion.div
                  key={`hand-${step}`}
                  className="absolute text-3xl pointer-events-none"
                  initial={{ x: 0, y: 20, opacity: 0 }}
                  animate={{
                    x: current.x * 0.7,
                    y: current.y * 0.7 + 20,
                    opacity: [0, 1, 1, 0.3],
                  }}
                  transition={{
                    duration: 1.2,
                    ease: "easeInOut",
                  }}
                >
                  <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className={`${tt.hand} drop-shadow-md`}>
                    <path d="M18 11V6a2 2 0 0 0-4 0v1M14 10V4a2 2 0 0 0-4 0v6M10 10V6a2 2 0 0 0-4 0v8l-1.46-1.46a2 2 0 0 0-2.83 2.83L6 19.5A8 8 0 0 0 22 17v-1a4 4 0 0 0-4-4h0" />
                  </svg>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Arrow indicators (static) */}
            <div className="absolute inset-0 pointer-events-none">
              {/* Right arrow */}
              <div className="absolute right-0 top-1/2 -translate-y-1/2 flex items-center gap-1">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className={tt.arrowYes}>
                  <path d="M5 12h14m-4-4l4 4-4 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span className={`text-xs font-semibold ${tt.labelYes}`}>{t("yes")}</span>
              </div>
              {/* Left arrow */}
              <div className="absolute left-0 top-1/2 -translate-y-1/2 flex items-center gap-1">
                <span className={`text-xs font-semibold ${tt.labelNo}`}>{t("no")}</span>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className={tt.arrowNo}>
                  <path d="M19 12H5m4-4l-4 4 4 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
              {/* Up arrow: jen když je DK povoleno */}
              {allowDk && (
                <div className="absolute top-0 left-1/2 -translate-x-1/2 flex flex-col items-center gap-1">
                  <span className={`text-xs font-semibold ${tt.labelDk}`}>{t("dk")}</span>
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className={tt.arrowDk}>
                    <path d="M12 19V5m-4 4l4-4 4 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </div>
              )}
            </div>
          </div>

          {/* Step indicators */}
          <div className="flex justify-center gap-2 mb-4">
            {Array.from({ length: numSteps }, (_, i) => i).map((i) => (
              <div
                key={i}
                className={`w-2 h-2 rounded-full transition-all duration-300 ${
                  step === i
                    ? `${tt.dotActive} w-6`
                    : step > i
                      ? tt.dotActive
                      : tt.dotInactive
                }`}
              />
            ))}
          </div>

          {/* Text instructions */}
          <div className="text-center space-y-2">
            <p className={`text-sm leading-relaxed ${tt.text}`}>
              {step === 0 && t("tutorial.swipeRight")}
              {step === 1 && t("tutorial.swipeLeft")}
              {allowDk && step === 2 && t("tutorial.swipeUp")}
              {step >= numSteps && t("tutorial.ready")}
            </p>
          </div>

          {/* Start button */}
          <button
            onClick={onDismiss}
            className={`w-full mt-6 py-3 rounded-xl font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
              theme === "night"
                ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                : "focus-visible:ring-amber-500 focus-visible:ring-offset-white"
            } ${step >= numSteps ? "btn-warm text-white" : tt.btnIdle}`}
          >
            {step >= numSteps ? t("tutorial.start") : t("tutorial.skip")}
          </button>
        </div>
      </div>
    </motion.div>
  );
}
