"use client";

import { useParams, usePathname, useRouter } from "next/navigation";
import clsx from "clsx";

const LOCALES = ["cs", "en"] as const;

// Přepínač jazyka CS/EN: prohodí segment locale v aktuální cestě a přesměruje.
// Sdílí se mezi úvodní stranou, přihlášením a administrací (přijímá night styl).
export default function LanguageSwitch({
  night,
  className,
}: {
  night: boolean;
  className?: string;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const params = useParams();
  const current = (params.locale as string) ?? "cs";

  const switchTo = (loc: string) => {
    if (loc === current) return;
    const segments = pathname.split("/");
    segments[1] = loc; // /<locale>/... → prohodit první segment
    router.push(segments.join("/") || `/${loc}`);
  };

  return (
    <div
      role="group"
      aria-label="Jazyk"
      className={clsx(
        "inline-flex items-center gap-0.5 rounded-full border p-0.5",
        night ? "bg-white/10 border-white/15" : "bg-white border-amber-900/10 shadow-sm",
        className
      )}
    >
      {LOCALES.map((loc) => {
        const active = loc === current;
        return (
          <button
            key={loc}
            type="button"
            onClick={() => switchTo(loc)}
            aria-pressed={active}
            className={clsx(
              "px-2.5 py-1 text-xs font-semibold uppercase rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
              night
                ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
                : "focus-visible:ring-amber-500 focus-visible:ring-offset-white",
              active
                ? night
                  ? "bg-amber-400/20 text-amber-300"
                  : "bg-amber-100 text-amber-700"
                : night
                  ? "text-zinc-400 hover:text-zinc-100"
                  : "text-zinc-500 hover:text-zinc-800"
            )}
          >
            {loc}
          </button>
        );
      })}
    </div>
  );
}
