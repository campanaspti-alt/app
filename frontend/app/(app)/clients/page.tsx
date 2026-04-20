"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { Plus, Search } from "lucide-react";
import { clientsApi } from "@/lib/api";
import type { ClientList } from "@/types";
import ClientCard from "@/components/ui/ClientCard";
import LoadingSpinner from "@/components/shared/LoadingSpinner";
import EmptyState from "@/components/shared/EmptyState";
import PageHeader from "@/components/layout/PageHeader";
import { getStoredUser } from "@/lib/auth";
import { Building2 } from "lucide-react";

export default function ClientsPage() {
  const [clients, setClients] = useState<ClientList[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const user = getStoredUser();

  const fetchClients = async (q?: string) => {
    setLoading(true);
    try {
      const data = await clientsApi.list(q, 1, 50);
      setClients(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchClients(); }, []);

  useEffect(() => {
    const timer = setTimeout(() => fetchClients(search || undefined), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const canCreate = user?.role === "admin" || user?.role === "editor";

  return (
    <div>
      <PageHeader
        title="Clientes"
        subtitle={`${clients.length} cliente${clients.length !== 1 ? "s" : ""} activo${clients.length !== 1 ? "s" : ""}`}
        actions={
          canCreate ? (
            <Link
              href="/clients/new"
              className="flex items-center gap-2 px-4 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors"
            >
              <Plus size={16} />
              Nuevo cliente
            </Link>
          ) : undefined
        }
      />

      {/* Search */}
      <div className="relative mb-6 max-w-xs">
        <Search size={15} className="absolute left-3 top-3 text-gray-400" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Buscar por nombre o empresa…"
          className="w-full pl-9 pr-4 py-2.5 border border-gray-200 rounded-xl text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all bg-white"
        />
      </div>

      {loading ? (
        <LoadingSpinner size="lg" label="Cargando clientes…" className="mt-20" />
      ) : clients.length === 0 ? (
        <EmptyState
          icon={Building2}
          title="Sin clientes"
          description={search ? "No se encontraron clientes con ese criterio" : "Creá el primer cliente para empezar"}
          action={
            canCreate ? (
              <Link
                href="/clients/new"
                className="px-4 py-2 bg-pti-dark text-white rounded-lg text-sm font-semibold hover:bg-pti-medium transition-colors"
              >
                Crear cliente
              </Link>
            ) : undefined
          }
        />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {clients.map((client) => (
            <ClientCard key={client.id} client={client} />
          ))}
        </div>
      )}
    </div>
  );
}
