"use client";

import { useCallback, useEffect, useState } from "react";
import type { SwipeTheme } from "@/components/swipe/SwipeCard";

const STORAGE_KEY = "respondent_theme";

// Režim respondentského průchodu: výchozí podle prefers-color-scheme,
// ruční přepnutí má přednost a pamatuje se v localStorage.
export function useRespondentTheme() {
  const [theme, setTheme] = useState<SwipeTheme>("solid");

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");

    const apply = () => {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored === "solid" || stored === "night") {
        setTheme(stored);
      } else {
        setTheme(media.matches ? "night" : "solid");
      }
    };

    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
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
