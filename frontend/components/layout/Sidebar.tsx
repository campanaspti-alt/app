"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronLeft, ChevronRight, Search, LogOut, Settings, Users, BarChart2 } from "lucide-react";
import { cn, truncate } from "@/lib/utils";
import { COUNTRY_FLAGS } from "@/types";
import { clientsApi } from "@/lib/api";
import { getStoredUser, clearAuth } from "@/lib/auth";
import type { ClientList, User } from "@/types";

interface Props {
  collapsed: boolean;
  onToggle: () => void;
}

export default function Sidebar({ collapsed, onToggle }: Props) {
  const pathname = usePathname();
  const [clients, setClients] = useState<ClientList[]>([]);
  const [search, setSearch] = useState("");
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    setUser(getStoredUser());
    clientsApi.list(undefined, 1, 50).then(setClients).catch(() => {});
  }, []);

  const filtered = clients.filter(
    (c) =>
      !search ||
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.company.toLowerCase().includes(search.toLowerCase())
  );

  const handleLogout = () => {
    clearAuth();
    window.location.href = "/login";
  };

  return (
    <aside
      className={cn(
        "flex flex-col h-screen bg-pti-dark text-white transition-all duration-300 flex-shrink-0",
        collapsed ? "w-16" : "w-60"
      )}
    >
      {/* Logo */}
      <div className="flex items-center justify-between px-4 py-4 border-b border-white/10">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <span className="text-pti-gold text-xl font-bold">●</span>
            <span className="font-bold text-sm tracking-tight">PTI Analytics</span>
          </div>
        )}
        {collapsed && <span className="text-pti-gold text-xl font-bold mx-auto">●</span>}
        <button
          onClick={onToggle}
          className="p-1 rounded-lg hover:bg-white/10 text-white/60 hover:text-white transition-colors"
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* Search */}
      {!collapsed && (
        <div className="px-3 py-3">
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-2">
            <Search size={13} className="text-white/40 flex-shrink-0" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Buscar cliente…"
              className="bg-transparent text-xs text-white placeholder-white/40 outline-none w-full"
            />
          </div>
        </div>
      )}

      {/* Clients list */}
      <nav className="flex-1 overflow-y-auto px-2 py-2 space-y-0.5">
        {!collapsed && (
          <p className="text-xs text-white/30 uppercase tracking-wider px-2 py-1">Clientes</p>
        )}
        {filtered.map((client) => {
          const active = pathname.includes(`/clients/${client.id}`);
          const flag = COUNTRY_FLAGS[client.country] ?? "🌎";
          return (
            <Link
              key={client.id}
              href={`/clients/${client.id}/dashboard`}
              className={cn(
                "flex items-center gap-2.5 rounded-lg px-2 py-2 text-sm transition-colors",
                active
                  ? "bg-pti-gold/20 text-pti-gold"
                  : "text-white/70 hover:bg-white/10 hover:text-white"
              )}
              title={collapsed ? client.name : undefined}
            >
              <span className="w-7 h-7 rounded-md bg-pti-medium flex items-center justify-center text-xs font-bold flex-shrink-0">
                {client.name.charAt(0)}
              </span>
              {!collapsed && (
                <div className="min-w-0">
                  <p className="text-xs font-medium truncate">{truncate(client.name, 18)}</p>
                  <p className="text-xs text-white/40">{flag} {client.country}</p>
                </div>
              )}
            </Link>
          );
        })}

        {filtered.length === 0 && !collapsed && (
          <p className="text-xs text-white/30 px-2 py-4 text-center">Sin clientes</p>
        )}
      </nav>

      {/* Bottom nav */}
      <div className="border-t border-white/10 px-2 py-3 space-y-0.5">
        {user?.role === "admin" && (
          <Link
            href="/admin"
            className={cn(
              "flex items-center gap-2.5 rounded-lg px-2 py-2 text-sm text-white/70 hover:bg-white/10 hover:text-white transition-colors",
              pathname === "/admin" && "bg-pti-gold/20 text-pti-gold"
            )}
            title={collapsed ? "Admin" : undefined}
          >
            <Users size={16} className="flex-shrink-0" />
            {!collapsed && <span>Administración</span>}
          </Link>
        )}

        {/* User info */}
        <div className="flex items-center gap-2.5 px-2 py-2 mt-1">
          <div className="w-7 h-7 rounded-full bg-pti-gold/30 flex items-center justify-center text-xs font-bold text-pti-gold flex-shrink-0">
            {user?.name?.charAt(0) ?? "?"}
          </div>
          {!collapsed && (
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white truncate">{user?.name}</p>
              <p className="text-xs text-white/40 capitalize">{user?.role}</p>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="p-1 rounded-lg text-white/40 hover:text-pti-red hover:bg-pti-red/10 transition-colors"
            title="Cerrar sesión"
          >
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  );
}
