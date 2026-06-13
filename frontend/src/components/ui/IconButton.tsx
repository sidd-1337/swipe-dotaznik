"use client";

import clsx from "clsx";
import type { LucideIcon } from "lucide-react";
import type { AdminTheme } from "@/lib/adminTheme";

interface IconButtonProps {
  icon: LucideIcon;
  label: string;
  onClick?: () => void;
  variant?: "default" | "danger" | "accent";
  theme?: AdminTheme;
  className?: string;
}

/**
 * Icon button with a CSS tooltip that appears on hover.
 * Positioned absolutely, so it never pushes surrounding content.
 */
export default function IconButton({
  icon: Icon,
  label,
  onClick,
  variant = "default",
  theme = "solid",
  className,
}: IconButtonProps) {
  const night = theme === "night";
  return (
    <div className="relative group">
      <button
        type="button"
        onClick={onClick}
        aria-label={label}
        className={clsx(
          "p-2 rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1",
          night
            ? "focus-visible:ring-offset-[#16151f]"
            : "focus-visible:ring-offset-white",
          variant === "danger" &&
            (night
              ? "text-red-400 hover:bg-red-500/15 hover:text-red-300 focus-visible:ring-red-400"
              : "text-danger hover:bg-red-100 hover:text-red-700 focus-visible:ring-red-500"),
          variant === "accent" &&
            (night
              ? "text-amber-300 hover:bg-amber-400/15 focus-visible:ring-amber-400"
              : "hover:bg-primary-light text-primary focus-visible:ring-amber-500"),
          variant === "default" &&
            (night
              ? "text-zinc-400 hover:bg-white/10 hover:text-zinc-100 focus-visible:ring-amber-400"
              : "hover:bg-slate-100 text-text-secondary focus-visible:ring-amber-500"),
          className
        )}
      >
        <Icon className="w-4 h-4" />
      </button>
      <span className="pointer-events-none absolute -top-8 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-md bg-slate-900 px-2 py-1 text-xs font-medium text-white opacity-0 group-hover:opacity-100 transition-opacity z-50 shadow-lg">
        {label}
      </span>
    </div>
  );
}
