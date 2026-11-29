"use client";

import { useEffect, useId, useState } from "react";
import clsx from "clsx";
import { ApiError } from "@/lib/api";
import InfoTooltip from "@/components/ui/InfoTooltip";

// Stejné pravidlo jako na backendu (schemas/alias.py).
const ALIAS_PATTERN = /^[A-Za-z][A-Za-z0-9_]{0,31}$/;
// Vyhrazené výchozí názvy sloupců: q{n}, q{n}_..., info, info_...
const RESERVED_PATTERN = /^(q\d+(_|$)|info(_|$))/i;

interface AliasInputProps {
  label: string;
  tooltip: string;
  placeholder: string;
  invalidMessage: string;
  reservedMessage: string;
  conflictMessage: string;
  value: string | null;
  fieldClass: string;
  night: boolean;
  // Uloží alias (null = smazat). Při chybě musí vyhodit výjimku.
  onSave: (alias: string | null) => Promise<void>;
}

/**
 * Textové pole aliasu s lokálním konceptem. Na rozdíl od ostatních polí se
 * neukládá při každém stisku klávesy, ale až po opuštění pole nebo Enteru,
 * protože průběžný stav (např. "1") by byl neplatný a kolize by se hlásily
 * i u nedopsaných hodnot. Při chybě zůstává koncept, aby ho šlo opravit.
 */
export default function AliasInput({
  label,
  tooltip,
  placeholder,
  invalidMessage,
  reservedMessage,
  conflictMessage,
  value,
  fieldClass,
  night,
  onSave,
}: AliasInputProps) {
  const [draft, setDraft] = useState(value ?? "");
  const [error, setError] = useState<string | null>(null);
  const errorId = useId();
  const inputId = useId();

  // Hodnota ze serveru se změnila zvenčí (načtení, uložení) -> sladit koncept.
  useEffect(() => {
    setDraft(value ?? "");
  }, [value]);

  const commit = async () => {
    const trimmed = draft.trim();
    const next = trimmed === "" ? null : trimmed;
    if (next !== null && !ALIAS_PATTERN.test(next)) {
      setError(invalidMessage);
      return;
    }
    if (next !== null && RESERVED_PATTERN.test(next)) {
      setError(reservedMessage);
      return;
    }
    if (next === (value ?? null)) {
      setDraft(next ?? "");
      setError(null);
      return;
    }
    try {
      await onSave(next);
      setDraft(next ?? "");
      setError(null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setError(conflictMessage);
      } else {
        setError(err instanceof Error ? err.message : invalidMessage);
      }
    }
  };

  return (
    <div>
      <label
        htmlFor={inputId}
        className="flex items-center text-xs text-text-secondary mb-1"
      >
        {label}
        <InfoTooltip text={tooltip} size={12} />
      </label>
      <input
        id={inputId}
        type="text"
        value={draft}
        maxLength={32}
        placeholder={placeholder}
        onChange={(e) => {
          setDraft(e.target.value);
          setError(null);
        }}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
        }}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
        className={clsx("w-full px-3 py-2 rounded-lg text-sm", fieldClass)}
      />
      {error && (
        <p
          id={errorId}
          role="alert"
          className={clsx("mt-1 text-xs", night ? "text-red-300" : "text-danger")}
        >
          {error}
        </p>
      )}
    </div>
  );
}
