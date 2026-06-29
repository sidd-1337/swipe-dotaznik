"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { TokenResponse } from "@/types";
import ThemeToggle from "@/components/ui/ThemeToggle";
import LanguageSwitch from "@/components/ui/LanguageSwitch";
import { useAdminThemeState } from "@/lib/adminTheme";

export default function LoginPage() {
  const t = useTranslations("auth");
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const { theme, toggleTheme } = useAdminThemeState();
  const night = theme === "night";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const data = await api.post<TokenResponse>("/auth/login", {
        email,
        password,
      });
      api.setToken(data.access_token);
      localStorage.setItem("refresh_token", data.refresh_token);
      router.push(`/${locale}/admin/questionnaires`);
    } catch {
      setError(t("invalidCredentials"));
    } finally {
      setLoading(false);
    }
  };

  const inputClass = night
    ? "w-full px-4 py-3 rounded-xl border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none transition [color-scheme:dark]"
    : "w-full px-4 py-3 rounded-xl border border-amber-900/15 bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none transition";

  return (
    <div
      className={`theme-admin min-h-screen flex items-center justify-center p-4 ${
        night ? "night-bg" : "bg-[#f6f1e9]"
      }`}
    >
      <ThemeToggle theme={theme} onToggle={toggleTheme} />
      <LanguageSwitch night={night} className="fixed top-4 left-4 z-40" />

      <div className="w-full max-w-md">
        <div
          className={
            night
              ? "bg-white/[0.06] backdrop-blur-md rounded-2xl border border-white/10 night-card-shadow p-8"
              : "bg-white rounded-2xl border border-amber-900/10 shadow-[0_8px_30px_rgba(120,80,20,0.08)] p-8"
          }
        >
          <div className="text-center mb-8">
            <div className="w-16 h-16 btn-warm rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-md">
              <svg
                className="w-8 h-8 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                />
              </svg>
            </div>
            <h1
              className={`text-2xl font-bold tracking-tight ${
                night ? "text-zinc-100" : "text-zinc-900"
              }`}
            >
              {t("loginTitle")}
            </h1>
            <p className={`mt-1 ${night ? "text-zinc-400" : "text-zinc-600"}`}>
              {t("loginSubtitle")}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            {error && (
              <div
                role="alert"
                className={`text-sm p-3 rounded-lg ${
                  night
                    ? "bg-red-500/10 text-red-300 border border-red-500/30"
                    : "bg-red-50 text-danger"
                }`}
              >
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="login-email"
                className={`block text-sm font-medium mb-1 ${
                  night ? "text-zinc-300" : "text-zinc-800"
                }`}
              >
                {t("email")}
              </label>
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={inputClass}
                placeholder="email@example.com"
                required
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className={`block text-sm font-medium mb-1 ${
                  night ? "text-zinc-300" : "text-zinc-800"
                }`}
              >
                {t("password")}
              </label>
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={inputClass}
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className={`w-full py-3 btn-warm text-white font-semibold rounded-xl disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
                night
                  ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                  : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
              }`}
            >
              {loading ? "..." : t("login")}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
