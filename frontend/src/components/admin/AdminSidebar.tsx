"use client";

import { useTranslations } from "next-intl";
import { useParams, usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  ClipboardList,
  Users,
  LogOut,
  Plus,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  Moon,
  Sun,
} from "lucide-react";
import clsx from "clsx";
import type { AdminTheme } from "@/lib/adminTheme";
import LanguageSwitch from "@/components/ui/LanguageSwitch";

const navItems = [
  { key: "questionnaires", icon: ClipboardList, href: "/admin/questionnaires" },
  { key: "users", icon: Users, href: "/admin/users", adminOnly: true },
];

interface Props {
  collapsed: boolean;
  onToggle: () => void;
  mobileOpen?: boolean;
  onMobileClose?: () => void;
  theme: AdminTheme;
  onThemeToggle: () => void;
  role?: string | null;
}

export default function AdminSidebar({
  collapsed,
  onToggle,
  mobileOpen = false,
  onMobileClose,
  theme,
  onThemeToggle,
  role,
}: Props) {
  const t = useTranslations("admin");
  const tt = useTranslations("theme");
  const pathname = usePathname();
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;
  const night = theme === "night";

  const handleLogout = () => {
    api.setToken(null);
    router.push(`/${locale}/login`);
  };

  const navigate = (href: string) => {
    router.push(`/${locale}${href}`);
    onMobileClose?.();
  };

  // On mobile the drawer is always full-width (labels visible). On desktop
  // honour the collapsed prop.
  const showLabels = mobileOpen || !collapsed;

  // Sjednocené třídy pro neaktivní řádky (nav, odhlášení, přepínač režimu).
  const rowIdle = night
    ? "text-zinc-300 border-transparent hover:bg-white/10 hover:text-white hover:border-white/10"
    : "text-text-secondary border-transparent hover:bg-slate-100 hover:text-text-primary hover:border-border-card";

  // Viditelný focus stav pro klávesnici (WCAG 2.4.11), barva podle režimu.
  const focusRing = night
    ? "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0b0b12]"
    : "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2 focus-visible:ring-offset-white";

  return (
    <>
    {/* Mobile backdrop */}
    {mobileOpen && (
      <div
        className="fixed inset-0 bg-black/40 z-30 md:hidden"
        onClick={onMobileClose}
        aria-hidden="true"
      />
    )}
    <aside
      id="admin-sidebar"
      className={clsx(
        "flex flex-col transition-transform duration-200 border-r",
        night
          ? "bg-white/[0.06] backdrop-blur-md border-white/10"
          : "bg-white border-border-card",
        // Mobile: fixed off-canvas drawer (always 16rem wide when open)
        "fixed inset-y-0 left-0 z-40 w-64 md:static md:min-h-screen md:translate-x-0",
        mobileOpen ? "translate-x-0" : "-translate-x-full",
        // Desktop width follows collapsed prop
        collapsed ? "md:w-16" : "md:w-64"
      )}
    >
      {/* Header with logo + collapse toggle */}
      <div
        className={clsx(
          "p-4 border-b flex items-center justify-between gap-2",
          night ? "border-white/10" : "border-border-card"
        )}
      >
        {showLabels && (
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 btn-warm rounded-xl flex items-center justify-center shrink-0">
              <ClipboardList className="w-5 h-5 text-white" />
            </div>
            <div className="min-w-0">
              <h2
                className={clsx(
                  "font-bold truncate",
                  night ? "text-zinc-100" : "text-text-primary"
                )}
              >
                SwipeDotazník
              </h2>
              <p
                className={clsx(
                  "text-xs",
                  night ? "text-zinc-400" : "text-text-secondary"
                )}
              >
                Admin Panel
              </p>
            </div>
          </div>
        )}
        {/* Mobile-only close button (visible only when drawer open) */}
        {mobileOpen && (
          <button
            type="button"
            onClick={onMobileClose}
            aria-label="Zavřít menu"
            className={clsx(
              "md:hidden p-2 rounded-lg transition-colors shrink-0",
              focusRing,
              night
                ? "text-zinc-300 hover:bg-white/10 hover:text-white"
                : "text-text-secondary hover:bg-slate-100 hover:text-text-primary"
            )}
          >
            <X className="w-5 h-5" />
          </button>
        )}
        {/* Desktop-only collapse toggle */}
        <button
          type="button"
          onClick={onToggle}
          aria-label={collapsed ? "Rozbalit panel" : "Sbalit panel"}
          title={collapsed ? "Rozbalit panel" : "Sbalit panel"}
          className={clsx(
            "hidden md:inline-flex p-2 rounded-lg transition-colors shrink-0",
            focusRing,
            night
              ? "text-zinc-300 hover:bg-white/10 hover:text-white"
              : "text-text-secondary hover:bg-slate-100 hover:text-text-primary",
            collapsed && "mx-auto"
          )}
        >
          {collapsed ? (
            <PanelLeftOpen className="w-5 h-5" />
          ) : (
            <PanelLeftClose className="w-5 h-5" />
          )}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1">
        {/* Položky jen pro adminy (Uživatelé) se psychologovi nezobrazují;
           dokud není role potvrzená, raději skryto, ať se „Uživatelé" neprobleskne. */}
        {navItems
          .filter((item) => !item.adminOnly || role === "admin")
          .map((item) => {
          const isActive = pathname.includes(item.href);
          return (
            <button
              key={item.key}
              onClick={() => navigate(item.href)}
              title={!showLabels ? t(item.key) : undefined}
              aria-label={t(item.key)}
              aria-current={isActive ? "page" : undefined}
              className={clsx(
                "w-full flex items-center gap-3 rounded-xl text-sm font-medium transition-colors border",
                focusRing,
                showLabels ? "px-4 py-3" : "justify-center p-3",
                isActive
                  ? night
                    ? "bg-amber-400/15 text-amber-300 border-amber-400/30 shadow-sm"
                    : "bg-primary-light text-primary-hover border-primary/30 shadow-sm"
                  : rowIdle
              )}
            >
              <item.icon className="w-5 h-5 shrink-0" />
              {showLabels && t(item.key)}
            </button>
          );
        })}

        <div className="pt-4">
          <button
            onClick={() => navigate("/admin/questionnaires/new")}
            title={!showLabels ? t("newQuestionnaire") : undefined}
            aria-label={t("newQuestionnaire")}
            className={clsx(
              "w-full flex items-center gap-3 rounded-xl text-sm font-medium btn-warm text-white shadow-card hover:shadow-card-hover",
              focusRing,
              showLabels ? "px-4 py-3" : "justify-center p-3"
            )}
          >
            <Plus className="w-5 h-5 shrink-0" />
            {showLabels && t("newQuestionnaire")}
          </button>
        </div>
      </nav>

      {/* Theme toggle + Logout */}
      <div
        className={clsx(
          "p-3 border-t space-y-1",
          night ? "border-white/10" : "border-border-card"
        )}
      >
        {showLabels && (
          <div className="flex justify-center pb-2">
            <LanguageSwitch night={night} />
          </div>
        )}
        <button
          onClick={onThemeToggle}
          title={!showLabels ? (night ? tt("switchToLight") : tt("switchToNight")) : undefined}
          aria-label={night ? tt("switchToLight") : tt("switchToNight")}
          className={clsx(
            "w-full flex items-center gap-3 rounded-xl text-sm font-medium border transition-colors",
            focusRing,
            showLabels ? "px-4 py-3" : "justify-center p-3",
            rowIdle
          )}
        >
          {night ? (
            <Sun className="w-5 h-5 shrink-0" aria-hidden="true" />
          ) : (
            <Moon className="w-5 h-5 shrink-0" aria-hidden="true" />
          )}
          {showLabels && (night ? tt("switchToLight") : tt("switchToNight"))}
        </button>
        <button
          onClick={handleLogout}
          title={!showLabels ? "Odhlásit se" : undefined}
          aria-label="Odhlásit se"
          className={clsx(
            "w-full flex items-center gap-3 rounded-xl text-sm font-medium border transition-colors",
            focusRing,
            showLabels ? "px-4 py-3" : "justify-center p-3",
            rowIdle
          )}
        >
          <LogOut className="w-5 h-5 shrink-0" aria-hidden="true" />
          {showLabels && "Odhlásit se"}
        </button>
      </div>
    </aside>
    </>
  );
}
