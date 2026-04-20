"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import toast from "react-hot-toast";
import { Eye, EyeOff } from "lucide-react";
import { authApi } from "@/lib/api";
import { saveAuth, isAuthenticated } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (isAuthenticated()) router.replace("/clients");
  }, [router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error("Completá email y contraseña");
      return;
    }
    setLoading(true);
    try {
      const { access_token, refresh_token, user } = await authApi.login(email, password);
      saveAuth(access_token, refresh_token, user);
      router.replace("/clients");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Credenciales inválidas");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-pti-gradient flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 mb-2">
            <span className="text-pti-gold text-4xl font-bold">●</span>
            <span className="text-white text-2xl font-bold tracking-tight">PTI Analytics</span>
          </div>
          <p className="text-white/50 text-sm">PTI Consulting Partner</p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-2xl shadow-2xl p-8">
          <h1 className="text-xl font-bold text-pti-dark mb-1">Iniciar sesión</h1>
          <p className="text-sm text-gray-500 mb-6">Accedé a tu plataforma de análisis</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1.5">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="tu@email.com"
                className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all"
                required
                autoComplete="email"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-1.5">Contraseña</label>
              <div className="relative">
                <input
                  type={showPwd ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all pr-11"
                  required
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPwd(!showPwd)}
                  className="absolute right-3 top-3.5 text-gray-400 hover:text-gray-600"
                >
                  {showPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-pti-dark text-white rounded-xl font-semibold text-sm hover:bg-pti-medium transition-colors disabled:opacity-60 mt-2"
            >
              {loading ? "Iniciando sesión…" : "Ingresar"}
            </button>
          </form>

          <div className="text-center mt-5">
            <a href="mailto:admin@pticonsultingpartner.com" className="text-xs text-gray-400 hover:text-pti-gold transition-colors">
              ¿Olvidaste tu contraseña? Contactá al administrador
            </a>
          </div>
        </div>

        <p className="text-center text-white/30 text-xs mt-6">
          pticonsultingpartner.com
        </p>
      </div>
    </div>
  );
}
