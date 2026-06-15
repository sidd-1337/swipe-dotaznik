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
import { useAdminTheme } from "@/lib/adminTheme";

export default function UsersPage() {
  const t = useTranslations("admin");
  const tc = useTranslations("common");
  const { theme } = useAdminTheme();
  const night = theme === "night";
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newUser, setNewUser] = useState({
    email: "",
    password: "",
    full_name: "",
    role: "psychologist",
  });
  const [pwUserId, setPwUserId] = useState<string | null>(null);
  const [pwValue, setPwValue] = useState("");

  // Vstupní pole musí mít explicitní noční styl, jinak nativní prvky zůstanou
  // bílé a nečitelné. Geometrie (padding, rounded) se přidává u konkrétního pole.
  const fieldClass = night
    ? "border border-white/15 bg-white/[0.06] text-zinc-100 placeholder:text-zinc-500 focus:ring-2 focus:ring-amber-400 focus:border-transparent outline-none [color-scheme:dark]"
    : "border border-border-card bg-white text-zinc-900 placeholder:text-zinc-400 focus:ring-2 focus:ring-amber-500 focus:border-transparent outline-none";
  const focusRing = clsx(
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
    night
      ? "focus-visible:ring-amber-400 focus-visible:ring-offset-[#0b0b12]"
      : "focus-visible:ring-amber-500 focus-visible:ring-offset-[#f6f1e9]"
  );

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

  const changePassword = async (user: User, e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.patch<User>(`/users/${user.id}`, { password: pwValue });
      setPwUserId(null);
      setPwValue("");
      toast.success("Heslo změněno");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Změna hesla selhala.");
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className={clsx("h-7 w-40 rounded-md animate-pulse mb-8", night ? "bg-white/10" : "bg-slate-200/80")} />
        <div className="bg-surface rounded-xl border border-border-card shadow-card p-4 space-y-2">
          <TableRowSkeleton cols={5} night={night} />
          <TableRowSkeleton cols={5} night={night} />
          <TableRowSkeleton cols={5} night={night} />
        </div>
      </div>
    );
  }

  return (
    <PageTransition>
    <div className="max-w-4xl mx-auto">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-6">
        <h1 className="text-2xl font-bold text-text-primary">{t("users")}</h1>
        <button
          type="button"
          onClick={() => setShowCreate(!showCreate)}
          className={clsx(
            "self-start sm:self-auto flex items-center gap-2 px-5 py-3 btn-warm text-white font-semibold rounded-xl transition-colors",
            focusRing
          )}
        >
          <Plus className="w-5 h-5" />
          Nový uživatel
        </button>
      </div>

      {showCreate && (
        <form
          onSubmit={createUser}
          className="bg-surface rounded-xl border border-border-card shadow-card p-6 mb-6 space-y-4"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <input
              type="text"
              value={newUser.full_name}
              onChange={(e) =>
                setNewUser({ ...newUser, full_name: e.target.value })
              }
              placeholder="Jméno"
              required
              className={clsx("px-4 py-3 rounded-xl", fieldClass)}
            />
            <input
              type="email"
              value={newUser.email}
              onChange={(e) =>
                setNewUser({ ...newUser, email: e.target.value })
              }
              placeholder="E-mail"
              required
              className={clsx("px-4 py-3 rounded-xl", fieldClass)}
            />
            <input
              type="password"
              value={newUser.password}
              onChange={(e) =>
                setNewUser({ ...newUser, password: e.target.value })
              }
              placeholder="Heslo"
              required
              className={clsx("px-4 py-3 rounded-xl", fieldClass)}
            />
            <select
              value={newUser.role}
              onChange={(e) =>
                setNewUser({ ...newUser, role: e.target.value })
              }
              aria-label="Role"
              className={clsx(
                "px-4 py-3 rounded-xl",
                fieldClass,
                night && "[&>option]:bg-[#16151f] [&>option]:text-zinc-100"
              )}
            >
              <option value="psychologist">Psycholog</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className={clsx(
                "px-4 py-2 rounded-lg transition-colors",
                focusRing,
                night
                  ? "text-zinc-300 hover:bg-white/10 hover:text-zinc-100"
                  : "text-text-secondary hover:bg-gray-50"
              )}
            >
              {tc("cancel")}
            </button>
            <button
              type="submit"
              className={clsx("px-6 py-2 btn-warm text-white rounded-xl font-medium", focusRing)}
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
          theme={theme}
          action={{
            label: "Nový uživatel",
            icon: Plus,
            onClick: () => setShowCreate(true),
          }}
        />
      ) : (
      <div className="bg-surface rounded-xl border border-border-card shadow-card overflow-x-auto">
        <table className="w-full min-w-[480px]">
          <thead>
            <tr className={clsx("border-b border-border-card", night ? "bg-white/5" : "bg-gray-50")}>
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
              <tr key={user.id} className={clsx("border-b", night ? "border-white/5" : "border-gray-50")}>
                <td className="p-4 text-text-primary">{user.full_name}</td>
                <td className="p-4 text-text-secondary">{user.email}</td>
                <td className="p-4">
                  <span
                    className={clsx(
                      "px-2 py-0.5 rounded-full text-xs font-medium",
                      night ? "bg-sky-400/15 text-sky-300" : "bg-blue-100 text-blue-700"
                    )}
                  >
                    {user.role}
                  </span>
                </td>
                <td className="p-4">
                  <span
                    className={clsx(
                      "px-2 py-0.5 rounded-full text-xs font-medium",
                      user.is_active
                        ? night
                          ? "bg-emerald-400/15 text-emerald-300"
                          : "bg-green-100 text-green-700"
                        : night
                          ? "bg-white/10 text-zinc-400"
                          : "bg-gray-100 text-gray-500"
                    )}
                  >
                    {user.is_active ? tc("active") : tc("inactive")}
                  </span>
                </td>
                <td className="p-4">
                  {pwUserId === user.id ? (
                    <form
                      onSubmit={(e) => changePassword(user, e)}
                      className="flex flex-wrap items-center gap-2"
                    >
                      <input
                        type="password"
                        value={pwValue}
                        onChange={(e) => setPwValue(e.target.value)}
                        placeholder="Nové heslo"
                        required
                        autoFocus
                        className={clsx("px-3 py-1.5 rounded-lg text-sm", fieldClass)}
                      />
                      <button
                        type="submit"
                        className={clsx(
                          "text-sm font-medium rounded",
                          focusRing,
                          night ? "text-amber-400 hover:text-amber-300" : "text-amber-600 hover:text-amber-700"
                        )}
                      >
                        Uložit
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setPwUserId(null);
                          setPwValue("");
                        }}
                        className={clsx(
                          "text-sm text-text-secondary hover:text-text-primary rounded",
                          focusRing
                        )}
                      >
                        Zrušit
                      </button>
                    </form>
                  ) : (
                    <div className="flex flex-wrap items-center gap-4">
                      <button
                        type="button"
                        onClick={() => {
                          setPwUserId(user.id);
                          setPwValue("");
                        }}
                        className={clsx(
                          "text-sm font-medium rounded",
                          focusRing,
                          night ? "text-amber-400 hover:text-amber-300" : "text-amber-600 hover:text-amber-700"
                        )}
                      >
                        Změnit heslo
                      </button>
                      <span aria-hidden="true" className="text-text-secondary">·</span>
                      <button
                        type="button"
                        onClick={() => toggleActive(user)}
                        className={clsx(
                          "text-sm text-text-secondary hover:text-text-primary rounded",
                          focusRing
                        )}
                      >
                        {user.is_active ? "Deaktivovat" : "Aktivovat"}
                      </button>
                    </div>
                  )}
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
