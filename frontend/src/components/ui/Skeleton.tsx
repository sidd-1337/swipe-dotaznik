import clsx from "clsx";
import type { AdminTheme } from "@/lib/adminTheme";

export function Skeleton({
  className,
  night,
}: {
  className?: string;
  night?: boolean;
}) {
  return (
    <div
      className={clsx(
        "animate-pulse rounded-md",
        night ? "bg-white/10" : "bg-slate-200/80",
        className
      )}
    />
  );
}

// Karta a stat karta sdílí téma s adminem (solid = bílá, night = sklo).
function cardClass(theme: AdminTheme) {
  return theme === "night"
    ? "bg-white/[0.06] backdrop-blur-md border border-white/10"
    : "bg-white border border-border-card shadow-card";
}

export function CardSkeleton({ theme = "solid" }: { theme?: AdminTheme }) {
  const night = theme === "night";
  return (
    <div className={clsx("rounded-xl p-6", cardClass(theme))}>
      <div className="flex items-start justify-between">
        <div className="flex-1 space-y-3">
          <Skeleton className="h-5 w-48" night={night} />
          <Skeleton className="h-4 w-72" night={night} />
          <div className="flex gap-3">
            <Skeleton className="h-4 w-20" night={night} />
            <Skeleton className="h-4 w-24" night={night} />
            <Skeleton className="h-4 w-24" night={night} />
          </div>
        </div>
        <div className="flex gap-2">
          <Skeleton className="h-8 w-8 rounded-lg" night={night} />
          <Skeleton className="h-8 w-8 rounded-lg" night={night} />
          <Skeleton className="h-8 w-8 rounded-lg" night={night} />
        </div>
      </div>
    </div>
  );
}

export function StatCardSkeleton({ theme = "solid" }: { theme?: AdminTheme }) {
  const night = theme === "night";
  return (
    <div className={clsx("rounded-xl p-5", cardClass(theme))}>
      <Skeleton className="h-4 w-28 mb-3" night={night} />
      <Skeleton className="h-8 w-16" night={night} />
    </div>
  );
}

export function TableRowSkeleton({
  cols = 4,
  night = false,
}: {
  cols?: number;
  night?: boolean;
}) {
  return (
    <div className="flex items-center gap-4 py-3">
      {Array.from({ length: cols }).map((_, i) => (
        <Skeleton key={i} className="h-4 flex-1" night={night} />
      ))}
    </div>
  );
}
