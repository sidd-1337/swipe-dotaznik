"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { FormField } from "@/types";
import { ArrowLeft, Plus, Trash2, X } from "lucide-react";
import PageTransition from "@/components/ui/PageTransition";
import Breadcrumbs from "@/components/ui/Breadcrumbs";
import { CardSkeleton } from "@/components/ui/Skeleton";

const FIELD_TYPES = [
  "text",
  "textarea",
  "number",
  "email",
  "date",
  "dropdown",
  "radio",
  "checkbox",
];

const CHOICE_TYPES = new Set(["dropdown", "radio", "checkbox"]);

function getChoices(f: FormField): string[] {
  const c = f.options?.choices;
  return Array.isArray(c) ? (c as string[]) : [];
}

export default function FormFieldsPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;

  const [fields, setFields] = useState<FormField[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadFields();
  }, [questionnaireId]);

  const loadFields = async () => {
    try {
      const data = await api.get<FormField[]>(
        `/questionnaires/${questionnaireId}/form-fields`
      );
      setFields(data);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Nepodařilo se načíst pole.");
    } finally {
      setLoading(false);
    }
  };

  const addField = async () => {
    try {
      const f = await api.post<FormField>(
        `/questionnaires/${questionnaireId}/form-fields`,
        {
          field_label: "Nové pole",
          field_type: "text",
          is_required: false,
          order_index: fields.length + 1,
        }
      );
      setFields((prev) => [...prev, f]);
      toast.success("Pole přidáno");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Nepodařilo se přidat pole.");
    }
  };

  const updateField = async (id: string, data: Partial<FormField>) => {
    try {
      const updated = await api.patch<FormField>(`/form-fields/${id}`, data);
      setFields((prev) => prev.map((f) => (f.id === id ? updated : f)));
    } catch {
      // Tiché selhání při auto-save
    }
  };

  const deleteField = async (id: string) => {
    try {
      await api.delete(`/form-fields/${id}`);
      setFields((prev) => prev.filter((f) => f.id !== id));
      toast.success("Pole smazáno");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Smazání se nezdařilo.");
    }
  };

  if (loading) {
    return (
      <div className="max-w-3xl mx-auto">
        <div className="h-4 w-64 rounded-md bg-slate-200/80 animate-pulse mb-6" />
        <div className="h-7 w-56 rounded-md bg-slate-200/80 animate-pulse mb-8" />
        <div className="space-y-4">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
    );
  }

  return (
    <PageTransition>
    <div className="max-w-3xl mx-auto">
      <Breadcrumbs
        items={[
          { label: t("questionnaires"), href: `/${locale}/admin/questionnaires` },
          { label: t("questions"), href: `/${locale}/admin/questionnaires/${questionnaireId}/questions` },
          { label: t("respondentForm") },
        ]}
      />
      <button
        onClick={() =>
          router.push(`/${locale}/admin/questionnaires/${questionnaireId}/questions`)
        }
        className="flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {tc("back")}
      </button>

      <h1 className="text-2xl font-bold text-text-primary mb-2">
        {t("respondentForm")}
      </h1>
      <p className="text-text-secondary mb-6">
        Pole, která respondent vyplní před zahájením dotazníku
      </p>

      <div className="space-y-4">
        {fields.map((f, idx) => (
          <div
            key={f.id}
            className="bg-white rounded-xl border border-border-card shadow-card p-5"
          >
            <div className="grid grid-cols-12 gap-4 items-start">
              <div className="col-span-4">
                <label className="block text-xs text-text-secondary mb-1">
                  {t("fieldLabel")}
                </label>
                <input
                  type="text"
                  value={f.field_label}
                  onChange={(e) =>
                    updateField(f.id, { field_label: e.target.value })
                  }
                  className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                />
              </div>
              <div className="col-span-3">
                <label className="block text-xs text-text-secondary mb-1">
                  {t("fieldType")}
                </label>
                <select
                  value={f.field_type}
                  onChange={(e) =>
                    updateField(f.id, { field_type: e.target.value })
                  }
                  className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                >
                  {FIELD_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-span-3">
                <label className="block text-xs text-text-secondary mb-1">
                  {t("placeholder")}
                </label>
                <input
                  type="text"
                  value={f.placeholder || ""}
                  onChange={(e) =>
                    updateField(f.id, { placeholder: e.target.value || null })
                  }
                  className="w-full px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                />
              </div>
              <div className="col-span-1 flex items-center gap-2 pt-6">
                <label className="flex items-center gap-1 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={f.is_required}
                    onChange={(e) =>
                      updateField(f.id, { is_required: e.target.checked })
                    }
                    className="text-primary focus:ring-primary rounded"
                  />
                  <span className="text-xs text-text-secondary">*</span>
                </label>
              </div>
              <div className="col-span-1 pt-5">
                <button
                  onClick={() => deleteField(f.id)}
                  className="p-2 rounded-lg hover:bg-red-50 text-danger transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            {CHOICE_TYPES.has(f.field_type) && (
              <div className="mt-4 pt-4 border-t border-border-card">
                <label className="block text-xs text-text-secondary mb-2">
                  {t("fieldChoices", { type: f.field_type })}
                </label>
                <div className="space-y-2">
                  {getChoices(f).map((choice, ci) => (
                    <div key={ci} className="flex items-center gap-2">
                      <input
                        type="text"
                        value={choice}
                        onChange={(e) => {
                          const next = [...getChoices(f)];
                          next[ci] = e.target.value;
                          updateField(f.id, { options: { ...(f.options || {}), choices: next } });
                        }}
                        className="flex-1 px-3 py-2 border border-border-card rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                        placeholder={t("choicePlaceholder", { n: ci + 1 })}
                      />
                      <button
                        onClick={() => {
                          const next = getChoices(f).filter((_, i) => i !== ci);
                          updateField(f.id, { options: { ...(f.options || {}), choices: next } });
                        }}
                        className="p-2 rounded-lg hover:bg-red-50 text-danger transition-colors"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                  <button
                    onClick={() => {
                      const next = [...getChoices(f), ""];
                      updateField(f.id, { options: { ...(f.options || {}), choices: next } });
                    }}
                    className="flex items-center gap-2 text-sm text-primary hover:underline"
                  >
                    <Plus className="w-4 h-4" />
                    {t("addChoice")}
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}

        <button
          onClick={addField}
          className="w-full py-4 border-2 border-dashed border-border-card rounded-xl text-text-secondary hover:border-primary hover:text-primary transition-colors flex items-center justify-center gap-2"
        >
          <Plus className="w-5 h-5" />
          {t("addField")}
        </button>
      </div>
    </div>
    </PageTransition>
  );
}
