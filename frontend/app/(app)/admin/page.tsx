"use client";
import { useState, useEffect } from "react";
import { Plus, Shield } from "lucide-react";
import toast from "react-hot-toast";
import { adminApi } from "@/lib/api";
import type { User } from "@/types";
import PageHeader from "@/components/layout/PageHeader";
import StatusPill from "@/components/ui/StatusPill";
import LoadingSpinner from "@/components/shared/LoadingSpinner";
import { formatDate } from "@/lib/utils";

const ROLE_LABELS = { admin: "Admin", editor: "Editor", viewer: "Viewer" };
const ROLE_COLORS = {
  admin: "bg-purple-100 text-purple-700",
  editor: "bg-blue-100 text-blue-700",
  viewer: "bg-gray-100 text-gray-600",
};

export default function AdminPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ email: "", name: "", password: "", role: "editor" });
  const [creating, setCreating] = useState(false);

  const fetchUsers = async () => {
    setLoading(true);
    try { setUsers(await adminApi.users()); }
    finally { setLoading(false); }
  };

  useEffect(() => { fetchUsers(); }, []);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((p) => ({ ...p, [k]: e.target.value }));

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await adminApi.createUser(form);
      toast.success("Consultor creado");
      setShowForm(false);
      setForm({ email: "", name: "", password: "", role: "editor" });
      fetchUsers();
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al crear usuario");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Administración"
        subtitle="Gestión de usuarios y consultores PTI"
        actions={
          <button
            onClick={() => setShowForm(!showForm)}
            className="flex items-center gap-2 px-4 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors"
          >
            <Plus size={16} />
            Nuevo consultor
          </button>
        }
      />

      {showForm && (
        <div className="bg-white rounded-2xl border border-gray-200 p-6 mb-6 max-w-lg">
          <h3 className="font-semibold text-pti-dark mb-4">Crear consultor</h3>
          <form onSubmit={handleCreate} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-1.5">Nombre</label>
                <input value={form.name} onChange={set("name")} required
                  className="w-full px-3 py-2.5 border border-gray-200 rounded-xl text-sm outline-none focus:border-pti-gold" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-1.5">Email</label>
                <input type="email" value={form.email} onChange={set("email")} required
                  className="w-full px-3 py-2.5 border border-gray-200 rounded-xl text-sm outline-none focus:border-pti-gold" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-1.5">Contraseña</label>
                <input type="password" value={form.password} onChange={set("password")} required
                  className="w-full px-3 py-2.5 border border-gray-200 rounded-xl text-sm outline-none focus:border-pti-gold" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-1.5">Rol</label>
                <select value={form.role} onChange={set("role")}
                  className="w-full px-3 py-2.5 border border-gray-200 rounded-xl text-sm outline-none focus:border-pti-gold bg-white">
                  <option value="editor">Editor (consultor)</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
            </div>
            <div className="flex gap-3">
              <button type="button" onClick={() => setShowForm(false)}
                className="px-4 py-2.5 border border-gray-200 text-gray-600 rounded-xl text-sm font-medium hover:border-gray-300 transition-colors">
                Cancelar
              </button>
              <button type="submit" disabled={creating}
                className="px-6 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors disabled:opacity-60">
                {creating ? "Creando…" : "Crear consultor"}
              </button>
            </div>
          </form>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Cargando usuarios…" className="mt-16" />
      ) : (
        <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 bg-gray-50">
                <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Usuario</th>
                <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Rol</th>
                <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Estado</th>
                <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Creado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-pti-dark/10 flex items-center justify-center text-xs font-bold text-pti-dark">
                        {u.name.charAt(0)}
                      </div>
                      <div>
                        <p className="font-medium text-gray-800">{u.name}</p>
                        <p className="text-xs text-gray-500">{u.email}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-5 py-3">
                    <span className={`px-2 py-1 rounded-full text-xs font-semibold ${ROLE_COLORS[u.role] ?? ""}`}>
                      {ROLE_LABELS[u.role] ?? u.role}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <StatusPill status={u.is_active ? "active" : "paused"} />
                  </td>
                  <td className="px-5 py-3 text-xs text-gray-500">{formatDate(u.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
