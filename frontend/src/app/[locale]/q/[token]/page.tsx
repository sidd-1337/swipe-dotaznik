"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { QuestionnairePublicInfo, StartSessionResponse } from "@/types";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { useRespondentTheme } from "@/lib/useRespondentTheme";
import type { SwipeTheme } from "@/components/swipe/SwipeCard";

// Prostředí vstupního formuláře podle režimu: solid = denní, night = noční
const ENV_THEMES: Record<
  SwipeTheme,
  {
    page: string;
    card: string;
    chip: string;
    heading: string;
    secondary: string;
    label: string;
    required: string;
    input: string;
    spinner: string;
  }
> = {
  solid: {
    page: "bg-[#f6f1e9]",
    card: "bg-white rounded-2xl border border-amber-900/10 shadow-[0_8px_30px_rgba(120,80,20,0.08)]",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-700 font-semibold",
    heading: "text-zinc-900",
    secondary: "text-zinc-600",
    label: "text-zinc-800",
    required: "text-red-500",
    input:
      "border border-amber-900/15 bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent",
    spinner: "border-amber-500",
  },
  night: {
    page: "night-bg",
    card: "bg-white/[0.06] backdrop-blur-md rounded-2xl border border-white/10 night-card-shadow",
    chip: "inline-block text-[11px] uppercase tracking-[0.18em] text-amber-400/90 font-semibold",
    heading: "text-zinc-100",
    secondary: "text-zinc-400",
    label: "text-zinc-300",
    required: "text-red-400",
    input:
      "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent [color-scheme:dark] [&>option]:bg-[#16151f] [&>option]:text-zinc-100",
    spinner: "border-amber-400",
  },
};

export default function RespondentInfoPage() {
  const t = useTranslations("respondent");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const token = params.token as string;
  const locale = params.locale as string;
  const { theme, toggleTheme } = useRespondentTheme();
  const env = ENV_THEMES[theme];

  const [info, setInfo] = useState<QuestionnairePublicInfo | null>(null);
  const [formData, setFormData] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    loadInfo();
  }, [token]);

  const loadInfo = async () => {
    try {
      const data = await api.get<QuestionnairePublicInfo>(
        `/respond/${token}`
      );
      setInfo(data);
      // Initialize form data
      const initial: Record<string, string> = {};
      data.form_fields.forEach((f) => {
        initial[f.id] = "";
      });
      setFormData(initial);
    } catch {
      setError("Dotazník nebyl nalezen nebo není aktivní.");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      const result = await api.post<StartSessionResponse>(
        `/respond/${token}/start`,
        { fields: formData }
      );
      // Store session token and navigate to swipe
      sessionStorage.setItem("session_token", result.session_token);
      sessionStorage.setItem("questionnaire_title", result.questionnaire_title);
      sessionStorage.setItem(
        "total_questions",
        String(result.total_questions)
      );
      sessionStorage.setItem("allow_dk", String(info?.allow_dk ?? true));
      router.push(`/${locale}/q/${token}/swipe`);
    } catch {
      setError("Chyba při zahájení dotazníku");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className={`min-h-screen flex items-center justify-center ${env.page}`}>
        <div className={`animate-spin rounded-full h-8 w-8 border-b-2 ${env.spinner}`} />
      </div>
    );
  }

  if (error) {
    return (
      <div className={`min-h-screen flex items-center justify-center ${env.page} p-4`}>
        <ThemeToggle theme={theme} onToggle={toggleTheme} />
        <div className={`${env.card} p-8 max-w-md text-center`}>
          <p className={theme === "night" ? "text-red-300" : "text-red-600"}>
            {error}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={`min-h-screen flex items-center justify-center ${env.page} p-4`}>
      <ThemeToggle theme={theme} onToggle={toggleTheme} />

      <div className="w-full max-w-md">
        <div className={`${env.card} p-8`}>
          {/* Header */}
          <div className="text-center mb-8">
            <div className="w-16 h-16 btn-warm rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-md">
              <svg
                className="w-8 h-8 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
                />
              </svg>
            </div>
            <h1 className={`text-2xl font-bold tracking-tight ${env.heading}`}>
              {info?.title}
            </h1>
            {info?.description && (
              <p className={`mt-2 ${env.secondary}`}>{info.description}</p>
            )}
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {info?.form_fields && info.form_fields.length > 0 && (
              <>
                <p className={`${env.chip} text-center w-full`}>
                  {t("fillInfo")}
                </p>
                {info.form_fields.map((field) => {
                  // Volby normalizujeme: trim, zahodit prázdné, odstranit duplicity.
                  // Chrání render před vadnými/legacy daty (prázdné sloty, duplicitní
                  // text = jinak kolize React klíčů a dvojitě zaškrtnuté radio).
                  const choices = Array.from(
                    new Set(
                      ((field.options?.choices as string[]) || [])
                        .map((c) => (c ?? "").trim())
                        .filter(Boolean)
                    )
                  );
                  const isGroup =
                    (field.field_type === "radio" || field.field_type === "checkbox") &&
                    choices.length > 0;
                  const optionInputCls = `h-4 w-4 ${theme === "night" ? "accent-amber-400" : "accent-amber-600"} focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${theme === "night" ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"}`;
                  return (
                  <div key={field.id}>
                    <label
                      {...(isGroup ? {} : { htmlFor: `field-${field.id}` })}
                      id={`field-label-${field.id}`}
                      className={`block text-sm font-medium mb-1 ${env.label}`}
                    >
                      {field.field_label}
                      {field.is_required && (
                        <span className={`ml-1 ${env.required}`}>*</span>
                      )}
                    </label>
                    {field.field_type === "textarea" ? (
                      <textarea
                        id={`field-${field.id}`}
                        value={formData[field.id] || ""}
                        onChange={(e) =>
                          setFormData((prev) => ({
                            ...prev,
                            [field.id]: e.target.value,
                          }))
                        }
                        placeholder={field.placeholder || ""}
                        required={field.is_required}
                        rows={3}
                        className={`w-full px-4 py-3 rounded-xl outline-none resize-none ${env.input}`}
                      />
                    ) : field.field_type === "dropdown" ? (
                      <>
                        <select
                          id={`field-${field.id}`}
                          value={formData[field.id] || ""}
                          onChange={(e) =>
                            setFormData((prev) => ({
                              ...prev,
                              [field.id]: e.target.value,
                            }))
                          }
                          required={field.is_required}
                          className={`w-full px-4 py-3 rounded-xl outline-none ${env.input}`}
                        >
                          {/* Placeholder je vždy nezvolitelný (disabled) - je to jen úvodní
                              výzva, ne platná odpověď. */}
                          <option value="" disabled>
                            {field.placeholder || "Vyberte"}
                          </option>
                          {choices.map((choice, i) => (
                            <option key={`${field.id}-${i}`} value={choice}>
                              {choice}
                            </option>
                          ))}
                        </select>
                        {/* Nepovinný dropdown nejde vrátit na nezvolitelný placeholder,
                            proto tlačítko na vyčištění výběru. */}
                        {!field.is_required && formData[field.id] && (
                          <button
                            type="button"
                            onClick={() =>
                              setFormData((prev) => ({ ...prev, [field.id]: "" }))
                            }
                            className={`mt-2 text-xs underline rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${env.secondary} ${theme === "night" ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"}`}
                          >
                            {t("clearSelection")}
                          </button>
                        )}
                      </>
                    ) : field.field_type === "radio" ? (
                      <div
                        role="radiogroup"
                        aria-labelledby={`field-label-${field.id}`}
                        className="space-y-2"
                      >
                        {choices.map((choice, i) => (
                          <label
                            key={`${field.id}-${i}`}
                            htmlFor={`field-${field.id}-${i}`}
                            className={`flex items-center gap-2 cursor-pointer ${env.label}`}
                          >
                            <input
                              type="radio"
                              id={`field-${field.id}-${i}`}
                              name={`field-${field.id}`}
                              value={choice}
                              checked={formData[field.id] === choice}
                              onChange={(e) =>
                                setFormData((prev) => ({
                                  ...prev,
                                  [field.id]: e.target.value,
                                }))
                              }
                              required={field.is_required}
                              className={optionInputCls}
                            />
                            <span>{choice}</span>
                          </label>
                        ))}
                        {/* Radio nejde odkliknout; u nepovinného pole tlačítko na vyčištění
                            výběru (řeší i jednopoložkové radio, kde by respondent uvízl). */}
                        {!field.is_required && formData[field.id] && (
                          <button
                            type="button"
                            onClick={() =>
                              setFormData((prev) => ({ ...prev, [field.id]: "" }))
                            }
                            className={`text-xs underline rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${env.secondary} ${theme === "night" ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"}`}
                          >
                            {t("clearSelection")}
                          </button>
                        )}
                      </div>
                    ) : field.field_type === "checkbox" ? (
                      choices.length > 0 ? (
                        <div
                          role="group"
                          aria-labelledby={`field-label-${field.id}`}
                          className="space-y-2"
                        >
                          {choices.map((choice, i) => {
                            const selected = formData[field.id]
                              ? formData[field.id].split(", ")
                              : [];
                            return (
                              <label
                                key={`${field.id}-${i}`}
                                htmlFor={`field-${field.id}-${i}`}
                                className={`flex items-center gap-2 cursor-pointer ${env.label}`}
                              >
                                <input
                                  type="checkbox"
                                  id={`field-${field.id}-${i}`}
                                  name={`field-${field.id}`}
                                  value={choice}
                                  checked={selected.includes(choice)}
                                  onChange={(e) =>
                                    setFormData((prev) => {
                                      const cur = prev[field.id]
                                        ? prev[field.id].split(", ")
                                        : [];
                                      const next = e.target.checked
                                        ? [...cur, choice]
                                        : cur.filter((c) => c !== choice);
                                      return { ...prev, [field.id]: next.join(", ") };
                                    })
                                  }
                                  // Povinná skupina: native required na všech políčkách, dokud
                                  // není žádné zaškrtnuto, vynutí "aspoň jedno" (jinak by required
                                  // znamenalo "všechna zaškrtnutá"). ponytail: oddělovač ", "
                                  // nekoliduje s CSV delimiterem ";"; volby s čárkou v názvu mimo rozsah.
                                  required={
                                    field.is_required && !(formData[field.id] || "").trim()
                                  }
                                  className={optionInputCls}
                                />
                                <span>{choice}</span>
                              </label>
                            );
                          })}
                        </div>
                      ) : (
                        <label
                          htmlFor={`field-${field.id}`}
                          className={`flex items-center gap-2 cursor-pointer ${env.label}`}
                        >
                          <input
                            type="checkbox"
                            id={`field-${field.id}`}
                            checked={formData[field.id] === "true"}
                            onChange={(e) =>
                              setFormData((prev) => ({
                                ...prev,
                                [field.id]: e.target.checked ? "true" : "",
                              }))
                            }
                            required={field.is_required}
                            className={optionInputCls}
                          />
                          {field.placeholder && <span>{field.placeholder}</span>}
                        </label>
                      )
                    ) : (
                      <input
                        id={`field-${field.id}`}
                        type={field.field_type === "email" ? "email" : field.field_type === "number" ? "number" : field.field_type === "date" ? "date" : "text"}
                        value={formData[field.id] || ""}
                        onChange={(e) =>
                          setFormData((prev) => ({
                            ...prev,
                            [field.id]: e.target.value,
                          }))
                        }
                        placeholder={field.placeholder || ""}
                        required={field.is_required}
                        className={`w-full px-4 py-3 rounded-xl outline-none ${env.input}`}
                      />
                    )}
                  </div>
                  );
                })}
              </>
            )}

            <button
              type="submit"
              disabled={submitting}
              className={`w-full py-3 btn-warm text-white font-semibold rounded-xl disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
                theme === "night"
                  ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                  : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
              }`}
            >
              {submitting ? tc("loading") : t("startQuestionnaire")}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
