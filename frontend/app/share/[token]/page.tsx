"use client";
import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { AlertCircle } from "lucide-react";
import { reportsApi } from "@/lib/api";
import { formatDate, formatCurrency, formatROAS, formatPercent, formatCompact } from "@/lib/utils";
import PlatformChip from "@/components/ui/PlatformChip";
import LoadingSpinner from "@/components/shared/LoadingSpinner";

export default function SharedReportPage() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    reportsApi.getShared(token)
      .then(setData)
      .catch((err) => setError(err?.response?.data?.detail ?? "Link inválido o expirado"))
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <LoadingSpinner size="lg" label="Cargando reporte…" />
    </div>
  );

  if (error) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <AlertCircle size={48} className="text-pti-red mx-auto mb-4" />
        <h2 className="text-xl font-bold text-gray-800 mb-2">Reporte no disponible</h2>
        <p className="text-gray-500">{error}</p>
        <p className="text-sm text-gray-400 mt-2">Si creés que es un error, contactá a tu consultor PTI.</p>
      </div>
    </div>
  );

  const report = data?.report;
  const campaigns: any[] = data?.data?.campaigns ?? [];
  const summary = data?.data?.summary ?? {};
  const period = data?.data?.period ?? {};
  const clientName = data?.client_name ?? "";

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-pti-dark py-5 px-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-pti-gold text-2xl font-bold">●</span>
          <div>
            <p className="text-white font-bold text-lg leading-none">PTI Analytics</p>
            <p className="text-white/40 text-xs">PTI Consulting Partner</p>
          </div>
        </div>
        <div className="text-right">
          <p className="text-white font-semibold">{clientName}</p>
          {period.start && (
            <p className="text-white/50 text-xs">{formatDate(period.start)} — {formatDate(period.end)}</p>
          )}
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        <h1 className="text-2xl font-bold text-pti-dark mb-1">{report?.name}</h1>
        {period.start && (
          <p className="text-sm text-gray-500 mb-6">
            Período: {formatDate(period.start)} al {formatDate(period.end)}
          </p>
        )}

        {/* KPIs */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
          {[
            { label: "Gasto total", value: formatCurrency(summary.total_spend ?? 0) },
            { label: "ROAS", value: formatROAS(summary.roas ?? 0) },
            { label: "Conversiones", value: formatCompact(summary.conversions ?? 0) },
            { label: "CTR", value: formatPercent(summary.ctr ?? 0) },
            { label: "Impresiones", value: formatCompact(summary.impressions ?? 0) },
            { label: "Clics", value: formatCompact(summary.clicks ?? 0) },
          ].map((kpi) => (
            <div key={kpi.label} className="bg-white rounded-xl border border-gray-200 p-4">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">{kpi.label}</p>
              <p className="text-xl font-bold text-pti-dark">{kpi.value}</p>
            </div>
          ))}
        </div>

        {/* Campaign table */}
        {campaigns.length > 0 && (
          <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden mb-8">
            <div className="px-5 py-4 border-b border-gray-100">
              <h3 className="font-semibold text-pti-dark">Detalle de campañas</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-gray-50 border-b border-gray-100">
                    <th className="px-4 py-3 text-left font-semibold text-gray-500 uppercase tracking-wider">Campaña</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-500 uppercase tracking-wider">Plataforma</th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-500 uppercase tracking-wider">Gasto</th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-500 uppercase tracking-wider">ROAS</th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-500 uppercase tracking-wider">Conv.</th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-500 uppercase tracking-wider">CTR</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {campaigns.map((c, i) => (
                    <tr key={i} className="hover:bg-gray-50">
                      <td className="px-4 py-3 font-medium text-gray-800 max-w-xs truncate">{c.name}</td>
                      <td className="px-4 py-3"><PlatformChip platform={c.platform ?? ""} /></td>
                      <td className="px-4 py-3 text-right">{formatCurrency(c.spend ?? 0)}</td>
                      <td className="px-4 py-3 text-right font-semibold">{formatROAS(c.roas ?? 0)}</td>
                      <td className="px-4 py-3 text-right">{formatCompact(c.conversions ?? 0)}</td>
                      <td className="px-4 py-3 text-right">{formatPercent(c.ctr ?? 0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 py-6 px-8 text-center">
        <p className="text-xs text-gray-400">
          Generado por <strong className="text-pti-dark">PTI Analytics</strong> —{" "}
          <a href="https://pticonsultingpartner.com" className="text-pti-gold hover:underline">
            pticonsultingpartner.com
          </a>{" "}
          — contacto@pticonsultingpartner.com
        </p>
        {report?.share_expires_at && (
          <p className="text-xs text-gray-300 mt-1">
            Este link expira el {formatDate(report.share_expires_at)}
          </p>
        )}
      </footer>
    </div>
  );
}
