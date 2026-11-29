"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { FormField } from "@/types";
import { ArrowLeft, Plus, Trash2, X } from "lucide-react";
import PageTransition from "@/components/ui/PageTransition";
import Breadcrumbs from "@/components/ui/Breadcrumbs";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { useAdminTheme } from "@/lib/adminTheme";
import AliasInput from "@/components/ui/AliasInput";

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

// Nezávazné navádění při tvorbě výběrových polí. Vrací i18n klíč varování nebo null.
// Neblokuje ukládání (editor ukládá po stisku a čte hodnotu ze serveru), jen upozorní.
function choicesWarningKey(f: FormField): string | null {
  if (!CHOICE_TYPES.has(f.field_type)) return null;
  const trimmed = getChoices(f).map((c) => (c ?? "").trim());
  if (trimmed.some((c) => c === "")) return "choicesWarnEmpty";
  if (new Set(trimmed).size < trimmed.length) return "choicesWarnDuplicate";
  if ((f.field_type === "radio" || f.field_type === "dropdown") && trimmed.length < 2)
    return "choicesWarnMin";
  if (f.field_type === "checkbox" && trimmed.some((c) => c.includes(",")))
    return "choicesWarnComma";
  return null;
}

export default function FormFieldsPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const router = useRouter();
  const params = useParams();
  const questionnaireId = params.id as string;
  const locale = params.locale as string;
  const { theme } = useAdminTheme();
  const night = theme === "night";

  const [fields, setFields] = useState<FormField[]>([]);
  const [loading, setLoading] = useState(true);

  // Vstupní pole musí mít explicitní noční styl, jinak nativní prvky zůstanou
  // bílé a nečitelné. Geometrie (padding, rounded) se přidává u konkrétního pole.
  const fieldClass = night
    ? "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none [color-scheme:dark]"
    : "border border-border-card bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none";
  const focusRing = clsx(
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
    night
      ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
      : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
  );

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

  // Alias se ukládá až po opuštění pole; chybu (např. 409) předává komponentě,
  // která ji zobrazí pod polem, proto zde výjimku nezachytáváme.
  const saveAlias = async (id: string, alias: string | null) => {
    const updated = await api.patch<FormField>(`/form-fields/${id}`, { alias });
    setFields((prev) => prev.map((f) => (f.id === id ? updated : f)));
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
        <div className={clsx("h-4 w-64 rounded-md animate-pulse mb-6", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className={clsx("h-7 w-56 rounded-md animate-pulse mb-8", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className="space-y-4">
          <CardSkeleton theme={theme} />
          <CardSkeleton theme={theme} />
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
        type="button"
        onClick={() =>
          router.push(`/${locale}/admin/questionnaires/${questionnaireId}/questions`)
        }
        className={clsx(
          "flex items-center gap-2 text-text-secondary hover:text-text-primary mb-6 transition-colors rounded",
          focusRing
        )}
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
            className="bg-surface rounded-xl border border-border-card shadow-card p-5"
          >
            <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 items-start">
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
                  className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
                />
              </div>
              <div className="col-span-3">
                <label className="block text-xs text-text-secondary mb-1">
                  {t("fieldType")}
                </label>
                <select
                  value={f.field_type}
                  onChange={(e) => {
                    const nt = e.target.value;
                    // Radio/checkbox: placeholder je k ničemu, zahodit ho.
                    // Dropdown: placeholder smí mít (nezvolitelná úvodní volba) - ponechat.
                    // Ne-výběrový typ: zahodit staré volby (jinak zůstanou v options).
                    updateField(
                      f.id,
                      nt === "radio" || nt === "checkbox"
                        ? { field_type: nt, placeholder: null }
                        : nt === "dropdown"
                          ? { field_type: nt }
                          : { field_type: nt, options: null }
                    );
                  }}
                  className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass, night && "[&>option]:bg-[#16151f] [&>option]:text-zinc-100")}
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
                {/* Popisek: u dropdownu slouží jako nezvolitelná úvodní volba (povoleno),
                    u radio/checkbox je k ničemu, proto tam zakázán a při přepnutí vymazán. */}
                <input
                  type="text"
                  value={f.placeholder || ""}
                  disabled={f.field_type === "radio" || f.field_type === "checkbox"}
                  onChange={(e) =>
                    updateField(f.id, { placeholder: e.target.value || null })
                  }
                  className={clsx(
                    "w-full px-3 py-2 rounded-lg text-sm",
                    fieldClass,
                    (f.field_type === "radio" || f.field_type === "checkbox") &&
                      "opacity-40 cursor-not-allowed"
                  )}
                />
              </div>
              <div className="col-span-1">
                <label className="block text-xs text-text-secondary mb-1">
                  {t("required")}
                </label>
                <label className="flex items-center h-9 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={f.is_required}
                    onChange={(e) =>
                      updateField(f.id, { is_required: e.target.checked })
                    }
                    className={clsx("text-primary focus:ring-primary rounded", night ? "[color-scheme:dark] focus:ring-offset-[#16151f]" : "focus:ring-offset-white")}
                  />
                </label>
              </div>
              <div className="col-span-1 pt-5">
                <button
                  type="button"
                  onClick={() => deleteField(f.id)}
                  className={clsx("p-2 rounded-lg transition-colors", focusRing, night ? "text-red-300 hover:bg-red-500/10" : "text-danger hover:bg-red-50")}
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="mt-4 sm:w-1/2">
              <AliasInput
                label={t("alias")}
                tooltip={t("tooltips.alias")}
                placeholder={`info_${f.field_label}`}
                invalidMessage={t("aliasInvalid")}
                reservedMessage={t("aliasReserved")}
                conflictMessage={t("aliasConflict")}
                value={f.alias}
                fieldClass={fieldClass}
                night={night}
                onSave={(alias) => saveAlias(f.id, alias)}
              />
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
                        className={clsx("flex-1 px-3 py-2 rounded-lg text-sm", fieldClass)}
                        placeholder={t("choicePlaceholder", { n: ci + 1 })}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          const next = getChoices(f).filter((_, i) => i !== ci);
                          updateField(f.id, { options: { ...(f.options || {}), choices: next } });
                        }}
                        className={clsx("p-2 rounded-lg transition-colors", focusRing, night ? "text-red-300 hover:bg-red-500/10" : "text-danger hover:bg-red-50")}
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() => {
                      const next = [...getChoices(f), ""];
                      updateField(f.id, { options: { ...(f.options || {}), choices: next } });
                    }}
                    className={clsx("flex items-center gap-2 text-sm text-primary hover:underline rounded", focusRing)}
                  >
                    <Plus className="w-4 h-4" />
                    {t("addChoice")}
                  </button>
                  {choicesWarningKey(f) && (
                    <p className={clsx("mt-1 text-xs", night ? "text-amber-300" : "text-amber-700")}>
                      {t(choicesWarningKey(f)!)}
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}

        <button
          type="button"
          onClick={addField}
          className={clsx(
            "w-full py-4 border-2 border-dashed border-border-card rounded-xl text-text-secondary hover:border-primary hover:text-primary transition-colors flex items-center justify-center gap-2",
            focusRing
          )}
        >
          <Plus className="w-5 h-5" />
          {t("addField")}
        </button>
      </div>
    </div>
    </PageTransition>
  );
}
