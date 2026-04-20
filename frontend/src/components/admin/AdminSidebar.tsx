"use client";

import { useTranslations } from "next-intl";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  ClipboardList,
  Users,
  LogOut,
  Plus,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";
import clsx from "clsx";

const navItems = [
  { key: "questionnaires", icon: ClipboardList, href: "/admin/questionnaires" },
  { key: "users", icon: Users, href: "/admin/users", adminOnly: true },
];

interface Props {
  collapsed: boolean;
  onToggle: () => void;
}

export default function AdminSidebar({ collapsed, onToggle }: Props) {
  const t = useTranslations("admin");
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    api.setToken(null);
    router.push("/cs/login");
  };

  return (
    <aside
      className={clsx(
        "bg-white border-r border-border-card min-h-screen flex flex-col transition-[width] duration-200",
        collapsed ? "w-16" : "w-64"
      )}
    >
      {/* Header with logo + collapse toggle */}
      <div className="p-4 border-b border-border-card flex items-center justify-between gap-2">
        {!collapsed && (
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
        <button
          type="button"
          onClick={onToggle}
          aria-label={collapsed ? "Rozbalit panel" : "Sbalit panel"}
          title={collapsed ? "Rozbalit panel" : "Sbalit panel"}
          className={clsx(
            "p-2 rounded-lg text-text-secondary hover:bg-slate-100 hover:text-text-primary transition-colors shrink-0",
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
              onClick={() => router.push(`/cs${item.href}`)}
              title={collapsed ? t(item.key) : undefined}
              className={clsx(
                "w-full flex items-center gap-3 rounded-xl text-sm font-medium transition-colors border",
                collapsed ? "justify-center p-3" : "px-4 py-3",
                isActive
                  ? "bg-primary-light text-primary-hover border-primary/30 shadow-sm"
                  : "text-text-secondary border-transparent hover:bg-slate-100 hover:text-text-primary hover:border-border-card"
              )}
            >
              <item.icon className="w-5 h-5 shrink-0" />
              {!collapsed && t(item.key)}
            </button>
          );
        })}

        <div className="pt-4">
          <button
            onClick={() => router.push("/cs/admin/questionnaires/new")}
            title={collapsed ? t("newQuestionnaire") : undefined}
            className={clsx(
              "w-full flex items-center gap-3 rounded-xl text-sm font-medium bg-primary text-white hover:bg-primary-hover transition-colors shadow-card hover:shadow-card-hover",
              collapsed ? "justify-center p-3" : "px-4 py-3"
            )}
          >
            <Plus className="w-5 h-5 shrink-0" />
            {!collapsed && t("newQuestionnaire")}
          </button>
        </div>
      </nav>

      {/* Logout */}
      <div className="p-3 border-t border-border-card">
        <button
          onClick={handleLogout}
          title={collapsed ? "Odhlásit se" : undefined}
          className={clsx(
            "w-full flex items-center gap-3 rounded-xl text-sm font-medium text-text-secondary border border-transparent hover:bg-slate-100 hover:text-text-primary hover:border-border-card transition-colors",
            collapsed ? "justify-center p-3" : "px-4 py-3"
          )}
        >
          <LogOut className="w-5 h-5 shrink-0" />
          {!collapsed && "Odhlásit se"}
        </button>
      </div>
    </aside>
  );
}
