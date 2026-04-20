"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { User } from "@/types";
import { Plus, Users as UsersIcon } from "lucide-react";
import clsx from "clsx";
import PageTransition from "@/components/ui/PageTransition";
import EmptyState from "@/components/ui/EmptyState";
import { TableRowSkeleton } from "@/components/ui/Skeleton";

export default function UsersPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newUser, setNewUser] = useState({
    email: "",
    password: "",
    full_name: "",
    role: "psychologist",
  });

  useEffect(() => {
    loadUsers();
  }, []);

  const loadUsers = async () => {
    try {
      const data = await api.get<User[]>("/users");
      setUsers(data);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Nemáte oprávnění.");
    } finally {
      setLoading(false);
    }
  };

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const user = await api.post<User>("/users", newUser);
      setUsers((prev) => [user, ...prev]);
      setShowCreate(false);
      setNewUser({ email: "", password: "", full_name: "", role: "psychologist" });
      toast.success("Uživatel vytvořen");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Vytvoření selhalo.");
    }
  };

  const toggleActive = async (user: User) => {
    try {
      const updated = await api.patch<User>(`/users/${user.id}`, {
        is_active: !user.is_active,
      });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      toast.success(updated.is_active ? "Aktivováno" : "Deaktivováno");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Změna se nezdařila.");
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className="h-7 w-40 rounded-md bg-slate-200/80 animate-pulse mb-8" />
        <div className="bg-white rounded-xl border border-border-card shadow-card p-4 space-y-2">
          <TableRowSkeleton cols={5} />
          <TableRowSkeleton cols={5} />
          <TableRowSkeleton cols={5} />
        </div>
      </div>
    );
  }

  return (
    <PageTransition>
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-text-primary">{t("users")}</h1>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="flex items-center gap-2 px-5 py-3 bg-primary hover:bg-primary-hover text-white font-semibold rounded-xl transition-colors"
        >
          <Plus className="w-5 h-5" />
          Nový uživatel
        </button>
      </div>

      {showCreate && (
        <form
          onSubmit={createUser}
          className="bg-white rounded-xl border border-border-card shadow-card p-6 mb-6 space-y-4"
        >
          <div className="grid grid-cols-2 gap-4">
            <input
              type="text"
              value={newUser.full_name}
              onChange={(e) =>
                setNewUser({ ...newUser, full_name: e.target.value })
              }
              placeholder="Jméno"
              required
              className="px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
            />
            <input
              type="email"
              value={newUser.email}
              onChange={(e) =>
                setNewUser({ ...newUser, email: e.target.value })
              }
              placeholder="E-mail"
              required
              className="px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
            />
            <input
              type="password"
              value={newUser.password}
              onChange={(e) =>
                setNewUser({ ...newUser, password: e.target.value })
              }
              placeholder="Heslo"
              required
              className="px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
            />
            <select
              value={newUser.role}
              onChange={(e) =>
                setNewUser({ ...newUser, role: e.target.value })
              }
              className="px-4 py-3 border border-border-card rounded-xl focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
            >
              <option value="psychologist">Psycholog</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="px-4 py-2 text-text-secondary hover:bg-gray-50 rounded-lg"
            >
              {tc("cancel")}
            </button>
            <button
              type="submit"
              className="px-6 py-2 bg-primary hover:bg-primary-hover text-white rounded-xl font-medium"
            >
              {tc("create")}
            </button>
          </div>
        </form>
      )}

      {users.length === 0 ? (
        <EmptyState
          icon={UsersIcon}
          title="Žádní uživatelé"
          description="Zatím nejsou vytvořeni žádní uživatelé. Začněte přidáním prvního."
          action={{
            label: "Nový uživatel",
            icon: Plus,
            onClick: () => setShowCreate(true),
          }}
        />
      ) : (
      <div className="bg-white rounded-xl border border-border-card shadow-card overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border-card bg-gray-50">
              <th className="text-left p-4 text-sm font-medium text-text-secondary">
                Jméno
              </th>
              <th className="text-left p-4 text-sm font-medium text-text-secondary">
                E-mail
              </th>
              <th className="text-left p-4 text-sm font-medium text-text-secondary">
                Role
              </th>
              <th className="text-left p-4 text-sm font-medium text-text-secondary">
                {tc("status")}
              </th>
              <th className="text-left p-4 text-sm font-medium text-text-secondary">
                {tc("actions")}
              </th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id} className="border-b border-gray-50">
                <td className="p-4 text-text-primary">{user.full_name}</td>
                <td className="p-4 text-text-secondary">{user.email}</td>
                <td className="p-4">
                  <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
                    {user.role}
                  </span>
                </td>
                <td className="p-4">
                  <span
                    className={clsx(
                      "px-2 py-0.5 rounded-full text-xs font-medium",
                      user.is_active
                        ? "bg-green-100 text-green-700"
                        : "bg-gray-100 text-gray-500"
                    )}
                  >
                    {user.is_active ? tc("active") : tc("inactive")}
                  </span>
                </td>
                <td className="p-4">
                  <button
                    onClick={() => toggleActive(user)}
                    className="text-sm text-text-secondary hover:text-text-primary"
                  >
                    {user.is_active ? "Deaktivovat" : "Aktivovat"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      )}
    </div>
    </PageTransition>
  );
}
