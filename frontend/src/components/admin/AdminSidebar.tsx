"use client";

import { useTranslations } from "next-intl";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  LayoutDashboard,
  ClipboardList,
  Users,
  LogOut,
  Plus,
} from "lucide-react";
import clsx from "clsx";

const navItems = [
  { key: "questionnaires", icon: ClipboardList, href: "/admin/questionnaires" },
  { key: "users", icon: Users, href: "/admin/users", adminOnly: true },
];

export default function AdminSidebar() {
  const t = useTranslations("admin");
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    api.setToken(null);
    router.push("/cs/login");
  };

  return (
    <aside className="w-64 bg-white border-r border-gray-100 min-h-screen flex flex-col">
      {/* Logo */}
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center">
            <ClipboardList className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="font-bold text-text-primary">SwipeDotazník</h2>
            <p className="text-xs text-text-secondary">Admin Panel</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1">
        {navItems.map((item) => {
          const isActive = pathname.includes(item.href);
          return (
            <button
              key={item.key}
              onClick={() => router.push(`/cs${item.href}`)}
              className={clsx(
                "w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary-light text-primary-hover"
                  : "text-text-secondary hover:bg-gray-50"
              )}
            >
              <item.icon className="w-5 h-5" />
              {t(item.key)}
            </button>
          );
        })}

        <div className="pt-4">
          <button
            onClick={() => router.push("/cs/admin/questionnaires/new")}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium bg-primary text-white hover:bg-primary-hover transition-colors"
          >
            <Plus className="w-5 h-5" />
            {t("newQuestionnaire")}
          </button>
        </div>
      </nav>

      {/* Logout */}
      <div className="p-4 border-t border-gray-100">
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium text-text-secondary hover:bg-gray-50 transition-colors"
        >
          <LogOut className="w-5 h-5" />
          Odhlásit se
        </button>
      </div>
    </aside>
  );
}
