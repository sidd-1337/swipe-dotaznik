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
    const next: SwipeTheme = stored === "night" ? "night" : "solid";
    setTheme(next);
    // Drž .night-preload na <html> v souladu s režimem (kvůli FOUC pozadí při
    // navigaci); respondentský průchod je výchozí denní, jen vědomá volba = noc.
    document.documentElement.classList.toggle("night-preload", next === "night");
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next = prev === "night" ? "solid" : "night";
      try {
        localStorage.setItem(STORAGE_KEY, next);
      } catch {}
      document.documentElement.classList.toggle("night-preload", next === "night");
      return next;
    });
  }, []);

  return { theme, toggleTheme };
}
