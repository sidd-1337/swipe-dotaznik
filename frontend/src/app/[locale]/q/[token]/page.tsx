"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { QuestionnairePublicInfo, StartSessionResponse } from "@/types";

export default function RespondentInfoPage() {
  const t = useTranslations("respondent");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const token = params.token as string;
  const locale = params.locale as string;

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
      router.push(`/${locale}/q/${token}/swipe`);
    } catch {
      setError("Chyba při zahájení dotazníku");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="bg-white rounded-2xl p-8 max-w-md text-center">
          <p className="text-danger">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-2xl shadow-lg p-8">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-primary rounded-2xl flex items-center justify-center mx-auto mb-4">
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
            <h1 className="text-2xl font-bold text-text-primary">
              {info?.title}
            </h1>
            {info?.description && (
              <p className="text-text-secondary mt-2">{info.description}</p>
            )}
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {info?.form_fields && info.form_fields.length > 0 && (
              <>
                <p className="text-sm text-text-secondary">{t("fillInfo")}</p>
                {info.form_fields.map((field) => (
                  <div key={field.id}>
                    <label className="block text-sm font-medium text-text-primary mb-1">
                      {field.field_label}
                      {field.is_required && (
                        <span className="text-danger ml-1">*</span>
                      )}
                    </label>
                    {field.field_type === "textarea" ? (
                      <textarea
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
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                      />
                    ) : field.field_type === "dropdown" ? (
                      <select
                        value={formData[field.id] || ""}
                        onChange={(e) =>
                          setFormData((prev) => ({
                            ...prev,
                            [field.id]: e.target.value,
                          }))
                        }
                        required={field.is_required}
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none bg-white"
                      >
                        <option value="" disabled>
                          {field.placeholder || "Vyberte"}
                        </option>
                        {((field.options?.choices as string[]) || []).map((choice) => (
                          <option key={choice} value={choice}>
                            {choice}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input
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
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                      />
                    )}
                  </div>
                ))}
              </>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors disabled:opacity-50"
            >
              {submitting ? tc("loading") : t("startQuestionnaire")}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
