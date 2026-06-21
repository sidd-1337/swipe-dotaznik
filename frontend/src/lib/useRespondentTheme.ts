"use client";

import { useCallback, useEffect, useState } from "react";
import type { SwipeTheme } from "@/components/swipe/SwipeCard";

const STORAGE_KEY = "respondent_theme";

// Režim respondentského průchodu: výchozí je vždy denní (solid) kvůli
// metodologické neutralitě prezentace, protože všichni respondenti vyplňují dotazník
// ve stejném vizuálním kontextu. Noční režim je pouze vědomá volba uživatele
// (uložená v localStorage), ne automatika z nastavení OS (prefers-color-scheme).
export function useRespondentTheme() {
  const [theme, setTheme] = useState<SwipeTheme>("solid");

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === "solid" || stored === "night") {
      setTheme(stored);
    }
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next = prev === "night" ? "solid" : "night";
      try {
        localStorage.setItem(STORAGE_KEY, next);
      } catch {}
      return next;
    });
  }, []);

  return { theme, toggleTheme };
}
