"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

export type AdminTheme = "solid" | "night";

const STORAGE_KEY = "admin_theme";

// Stav tématu adminu: výchozí podle prefers-color-scheme, ruční přepnutí má
// přednost a pamatuje se v localStorage. Stejný vzor jako useRespondentTheme.
export function useAdminThemeState() {
  const [theme, setTheme] = useState<AdminTheme>("solid");

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");

    const apply = () => {
      const stored = localStorage.getItem(STORAGE_KEY);
      const next: AdminTheme =
        stored === "solid" || stored === "night"
          ? stored
          : media.matches
            ? "night"
            : "solid";
      setTheme(next);
      // Drž .night-preload na <html> v souladu s aktuálním režimem (kvůli FOUC
      // pozadí při navigaci); inline skript ji nastavil už před vykreslením.
      document.documentElement.classList.toggle("night-preload", next === "night");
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
      document.documentElement.classList.toggle("night-preload", next === "night");
      return next;
    });
  }, []);

  return { theme, toggleTheme };
}

interface AdminThemeContextValue {
  theme: AdminTheme;
  toggleTheme: () => void;
}

const AdminThemeContext = createContext<AdminThemeContextValue>({
  theme: "solid",
  toggleTheme: () => {},
});

// Provider sdílí stav tématu mezi layoutem a stránkami (toggle v sidebaru
// musí překreslit obsah v <main>).
export function AdminThemeProvider({
  value,
  children,
}: {
  value: AdminThemeContextValue;
  children: React.ReactNode;
}) {
  return (
    <AdminThemeContext.Provider value={value}>
      {children}
    </AdminThemeContext.Provider>
  );
}

export function useAdminTheme() {
  return useContext(AdminThemeContext);
}
