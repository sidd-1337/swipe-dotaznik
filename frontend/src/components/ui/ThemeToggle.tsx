"use client";

import { Moon, Sun } from "lucide-react";
import { useTranslations } from "next-intl";

// Sdílené téma denního/nočního režimu (respondent i admin login).
interface ThemeToggleProps {
  theme: "solid" | "night";
  onToggle: () => void;
  /** Vykreslí přepínač jako běžný prvek layoutu (řádek s progress barem na
      swipe obrazovce) místo plovoucího fixed rohu, který se na nízkých
      mobilních viewportech překrýval s kartou. */
  inline?: boolean;
}

// Přepínač denního/nočního režimu (respondentský průchod i admin login)
export default function ThemeToggle({ theme, onToggle, inline = false }: ThemeToggleProps) {
  const t = useTranslations("theme");
  const night = theme === "night";

  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={night ? t("switchToLight") : t("switchToNight")}
      className={`${
        inline ? "shrink-0 w-9 h-9" : "fixed top-4 right-4 z-40 w-11 h-11"
      } rounded-full flex items-center justify-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
        night
          ? "bg-white/10 backdrop-blur-md border border-white/15 text-amber-300 hover:bg-white/20 focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
          : "bg-white border border-amber-900/10 text-amber-600 shadow-sm hover:bg-amber-50 focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
      }`}
    >
      {night ? (
        <Sun aria-hidden="true" className="w-5 h-5" />
      ) : (
        <Moon aria-hidden="true" className="w-5 h-5" />
      )}
    </button>
  );
}
