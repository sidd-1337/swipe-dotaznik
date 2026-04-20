"use client";

import clsx from "clsx";
import type { LucideIcon } from "lucide-react";

interface IconButtonProps {
  icon: LucideIcon;
  label: string;
  onClick?: () => void;
  variant?: "default" | "danger" | "accent";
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
  className,
}: IconButtonProps) {
  return (
    <div className="relative group">
      <button
        type="button"
        onClick={onClick}
        aria-label={label}
        className={clsx(
          "p-2 rounded-lg transition-colors",
          variant === "danger" && "text-danger hover:bg-red-100 hover:text-red-700",
          variant === "accent" && "hover:bg-primary-light text-primary",
          variant === "default" && "hover:bg-slate-100 text-text-secondary",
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
