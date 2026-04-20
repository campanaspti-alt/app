"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import toast from "react-hot-toast";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { clientsApi } from "@/lib/api";
import PageHeader from "@/components/layout/PageHeader";

const COUNTRIES = ["Argentina", "Chile", "Uruguay", "Colombia", "México", "España"];

export default function NewClientPage() {
  const router = useRouter();
  const [form, setForm] = useState({ name: "", company: "", country: "Argentina" });
  const [loading, setLoading] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((prev) => ({ ...prev, [k]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim() || !form.company.trim()) {
      toast.error("Completá nombre y empresa");
      return;
    }
    setLoading(true);
    try {
      const client = await clientsApi.create(form);
      toast.success("Cliente creado");
      router.push(`/clients/${client.id}/dashboard`);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al crear cliente");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-lg">
      <Link href="/clients" className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-pti-dark mb-4 transition-colors">
        <ArrowLeft size={14} /> Volver a clientes
      </Link>

      <PageHeader title="Nuevo cliente" subtitle="Agregá un nuevo cliente a la plataforma" />

      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1.5">Nombre del cliente *</label>
            <input
              value={form.name}
              onChange={set("name")}
              placeholder="ej: TiendaMax"
              className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1.5">Empresa / Razón social *</label>
            <input
              value={form.company}
              onChange={set("company")}
              placeholder="ej: TiendaMax S.A."
              className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-600 mb-1.5">País</label>
            <select
              value={form.country}
              onChange={set("country")}
              className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all bg-white"
            >
              {COUNTRIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>

          <div className="flex gap-3 pt-2">
            <Link
              href="/clients"
              className="flex-1 py-3 border border-gray-200 text-gray-600 rounded-xl font-semibold text-sm text-center hover:border-gray-300 transition-colors"
            >
              Cancelar
            </Link>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 py-3 bg-pti-dark text-white rounded-xl font-semibold text-sm hover:bg-pti-medium transition-colors disabled:opacity-60"
            >
              {loading ? "Creando…" : "Crear cliente"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
