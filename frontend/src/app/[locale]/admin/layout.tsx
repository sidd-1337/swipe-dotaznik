"use client";

import { useEffect, useState } from "react";
import { useParams, usePathname, useRouter } from "next/navigation";
import { Menu, ClipboardList } from "lucide-react";
import clsx from "clsx";
import { api } from "@/lib/api";
import type { User } from "@/types";
import AdminSidebar from "@/components/admin/AdminSidebar";
import { AdminThemeProvider, useAdminThemeState } from "@/lib/adminTheme";

const SIDEBAR_KEY = "admin-sidebar-collapsed";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const params = useParams();
  const pathname = usePathname();
  const locale = params.locale as string;
  const [ready, setReady] = useState(false);
  const [role, setRole] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { theme, toggleTheme } = useAdminThemeState();
  const night = theme === "night";
  // Noční režim je hotový pro chrome + seznam dotazníků + analytiku. Ostatní
  // hluboké stránky (zatím bez noční varianty) renderujeme ve světlém ostrově,
  // ať jejich světlý styl funguje korektně i s tmavým sidebarem kolem.
  const isNightReady =
    pathname.endsWith("/admin/questionnaires") ||
    pathname.endsWith("/analytics") ||
    pathname.endsWith("/results") ||
    pathname.endsWith("/questions") ||
    pathname.endsWith("/new") ||
    pathname.endsWith("/edit") ||
    pathname.endsWith("/admin/users") ||
    pathname.endsWith("/form-fields");
  const contentLight = night && !isNightReady;

  useEffect(() => {
    const token = api.getToken();
    if (!token) {
      router.push(`/${locale}/login`);
    } else {
      setReady(true);
      // Role řídí viditelnost položky „Uživatelé" a přístup na /admin/users.
      api.get<User>("/auth/me").then((u) => setRole(u.role)).catch(() => {});
    }
    try {
      const stored = localStorage.getItem(SIDEBAR_KEY);
      if (stored === "1") setCollapsed(true);
    } catch {}
  }, [router, locale]);

  // Psycholog nemá na správu uživatelů přístup; odkaz je skrytý, navíc hlídáme
  // i přímý vstup na /admin/users a přesměrujeme zpět na dotazníky.
  useEffect(() => {
    if (role && role !== "admin" && pathname.endsWith("/admin/users")) {
      router.replace(`/${locale}/admin/questionnaires`);
    }
  }, [role, pathname, locale, router]);

  // Lock body scroll while mobile drawer is open.
  useEffect(() => {
    if (mobileOpen) {
      const prev = document.body.style.overflow;
      document.body.style.overflow = "hidden";
      return () => {
        document.body.style.overflow = prev;
      };
    }
  }, [mobileOpen]);

  const toggleSidebar = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(SIDEBAR_KEY, next ? "1" : "0");
      } catch {}
      return next;
    });
  };

  if (!ready) {
    return (
      <div
        className={clsx(
          "theme-admin min-h-screen flex items-center justify-center",
          night ? "night-bg" : "bg-background"
        )}
      >
        <div
          className={clsx(
            "animate-spin rounded-full h-8 w-8 border-b-2",
            night ? "border-amber-400" : "border-primary"
          )}
        />
      </div>
    );
  }

  return (
    <div
      className={clsx(
        "theme-admin flex min-h-screen",
        night ? "night-bg" : "bg-background"
      )}
    >
      <AdminSidebar
        collapsed={collapsed}
        onToggle={toggleSidebar}
        mobileOpen={mobileOpen}
        onMobileClose={() => setMobileOpen(false)}
        theme={theme}
        onThemeToggle={toggleTheme}
        role={role}
      />
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Mobilní horní lišta */}
        <header
          className={clsx(
            "md:hidden sticky top-0 z-20 flex items-center gap-3 px-4 py-3 border-b",
            night
              ? "bg-white/[0.06] backdrop-blur-md border-white/10"
              : "bg-white border-border-card"
          )}
        >
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Otevřít menu"
            aria-expanded={mobileOpen}
            aria-controls="admin-sidebar"
            className={clsx(
              "p-2 -ml-2 rounded-lg transition-colors",
              night
                ? "text-zinc-300 hover:bg-white/10 hover:text-white"
                : "text-text-secondary hover:bg-slate-100 hover:text-text-primary"
            )}
          >
            <Menu className="w-6 h-6" aria-hidden="true" />
          </button>
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-8 h-8 btn-warm rounded-lg flex items-center justify-center shrink-0">
              <ClipboardList className="w-4 h-4 text-white" aria-hidden="true" />
            </div>
            <span
              className={clsx(
                "font-bold truncate",
                night ? "text-zinc-100" : "text-text-primary"
              )}
            >
              SwipeDotazník
            </span>
          </div>
        </header>
        <main
          className={clsx(
            "flex-1 p-4 md:p-8 text-text-primary",
            night && isNightReady && "theme-night",
            contentLight && "bg-[#f6f1e9]"
          )}
        >
          <AdminThemeProvider
            value={{ theme: contentLight ? "solid" : theme, toggleTheme }}
          >
            {children}
          </AdminThemeProvider>
        </main>
      </div>
    </div>
  );
}
