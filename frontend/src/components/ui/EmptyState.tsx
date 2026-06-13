"use client";

import type { LucideIcon } from "lucide-react";
import clsx from "clsx";
import type { AdminTheme } from "@/lib/adminTheme";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description?: string;
  theme?: AdminTheme;
  action?: {
    label: string;
    onClick: () => void;
    icon?: LucideIcon;
  };
}

export default function EmptyState({
  icon: Icon,
  title,
  description,
  theme = "solid",
  action,
}: EmptyStateProps) {
  const ActionIcon = action?.icon;
  const night = theme === "night";
  return (
    <div
      className={clsx(
        "rounded-2xl p-12 text-center",
        night
          ? "bg-white/[0.06] backdrop-blur-md border border-white/10 night-card-shadow"
          : "bg-white border border-border-card shadow-card"
      )}
    >
      <div
        className={clsx(
          "w-16 h-16 mx-auto mb-4 rounded-2xl flex items-center justify-center",
          night ? "bg-amber-400/15" : "bg-primary-light"
        )}
      >
        <Icon className={clsx("w-8 h-8", night ? "text-amber-300" : "text-primary")} />
      </div>
      <h3
        className={clsx(
          "text-lg font-semibold",
          night ? "text-zinc-100" : "text-text-primary"
        )}
      >
        {title}
      </h3>
      {description && (
        <p
          className={clsx(
            "mt-1 max-w-sm mx-auto",
            night ? "text-zinc-400" : "text-text-secondary"
          )}
        >
          {description}
        </p>
      )}
      {action && (
        <button
          type="button"
          onClick={action.onClick}
          className={clsx(
            "mt-6 inline-flex items-center gap-2 px-5 py-2.5 btn-warm text-white font-semibold rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2",
            night ? "focus-visible:ring-offset-[#0b0b12]" : "focus-visible:ring-offset-[#f6f1e9]"
          )}
        >
          {ActionIcon && <ActionIcon className="w-4 h-4" />}
          {action.label}
        </button>
      )}
    </div>
  );
}
