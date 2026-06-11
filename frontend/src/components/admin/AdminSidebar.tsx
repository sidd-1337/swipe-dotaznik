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
} from "lucide-react";
import clsx from "clsx";

const navItems = [
  { key: "questionnaires", icon: ClipboardList, href: "/admin/questionnaires" },
  { key: "users", icon: Users, href: "/admin/users", adminOnly: true },
];

interface Props {
  collapsed: boolean;
  onToggle: () => void;
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

export default function AdminSidebar({ collapsed, onToggle, mobileOpen = false, onMobileClose }: Props) {
  const t = useTranslations("admin");
  const pathname = usePathname();
  const router = useRouter();
  const params = useParams();
  const locale = params.locale as string;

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
        "bg-white border-r border-border-card flex flex-col transition-transform duration-200",
        // Mobile: fixed off-canvas drawer (always 16rem wide when open)
        "fixed inset-y-0 left-0 z-40 w-64 md:static md:min-h-screen md:translate-x-0",
        mobileOpen ? "translate-x-0" : "-translate-x-full",
        // Desktop width follows collapsed prop
        collapsed ? "md:w-16" : "md:w-64"
      )}
    >
      {/* Header with logo + collapse toggle */}
      <div className="p-4 border-b border-border-card flex items-center justify-between gap-2">
        {showLabels && (
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shrink-0">
              <ClipboardList className="w-5 h-5 text-white" />
            </div>
            <div className="min-w-0">
              <h2 className="font-bold text-text-primary truncate">
                SwipeDotazník
              </h2>
              <p className="text-xs text-text-secondary">Admin Panel</p>
            </div>
          </div>
        )}
        {/* Mobile-only close button (visible only when drawer open) */}
        {mobileOpen && (
          <button
            type="button"
            onClick={onMobileClose}
            aria-label="Zavřít menu"
            className="md:hidden p-2 rounded-lg text-text-secondary hover:bg-slate-100 hover:text-text-primary transition-colors shrink-0"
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
            "hidden md:inline-flex p-2 rounded-lg text-text-secondary hover:bg-slate-100 hover:text-text-primary transition-colors shrink-0",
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
        {navItems.map((item) => {
          const isActive = pathname.includes(item.href);
          return (
            <button
              key={item.key}
              onClick={() => navigate(item.href)}
              title={!showLabels ? t(item.key) : undefined}
              aria-label={t(item.key)}
              className={clsx(
                "w-full flex items-center gap-3 rounded-xl text-sm font-medium transition-colors border",
                showLabels ? "px-4 py-3" : "justify-center p-3",
                isActive
                  ? "bg-primary-light text-primary-hover border-primary/30 shadow-sm"
                  : "text-text-secondary border-transparent hover:bg-slate-100 hover:text-text-primary hover:border-border-card"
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
              "w-full flex items-center gap-3 rounded-xl text-sm font-medium bg-primary text-white hover:bg-primary-hover transition-colors shadow-card hover:shadow-card-hover",
              showLabels ? "px-4 py-3" : "justify-center p-3"
            )}
          >
            <Plus className="w-5 h-5 shrink-0" />
            {showLabels && t("newQuestionnaire")}
          </button>
        </div>
      </nav>

      {/* Logout */}
      <div className="p-3 border-t border-border-card">
        <button
          onClick={handleLogout}
          title={!showLabels ? "Odhlásit se" : undefined}
          aria-label="Odhlásit se"
          className={clsx(
            "w-full flex items-center gap-3 rounded-xl text-sm font-medium text-text-secondary border border-transparent hover:bg-slate-100 hover:text-text-primary hover:border-border-card transition-colors",
            showLabels ? "px-4 py-3" : "justify-center p-3"
          )}
        >
          <LogOut className="w-5 h-5 shrink-0" />
          {showLabels && "Odhlásit se"}
        </button>
      </div>
    </aside>
    </>
  );
}
