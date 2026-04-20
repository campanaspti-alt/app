"use client";
import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { Plus, Copy, CheckCheck } from "lucide-react";
import toast from "react-hot-toast";
import { reportsApi } from "@/lib/api";
import { getAccessToken } from "@/lib/auth";
import { getDateRange, dateToParam } from "@/lib/utils";
import type { Report } from "@/types";
import ReportCard from "@/components/reports/ReportCard";
import PageHeader from "@/components/layout/PageHeader";
import LoadingSpinner from "@/components/shared/LoadingSpinner";
import EmptyState from "@/components/shared/EmptyState";
import { FileText } from "lucide-react";

const ALL_METRICS = [
  { key: "spend", label: "Gasto" },
  { key: "roas", label: "ROAS" },
  { key: "conversions", label: "Conversiones" },
  { key: "ctr", label: "CTR" },
  { key: "impressions", label: "Impresiones" },
  { key: "clicks", label: "Clics" },
  { key: "purchases", label: "Compras" },
  { key: "cpc", label: "CPC" },
  { key: "cpm", label: "CPM" },
  { key: "reach", label: "Alcance" },
];

export default function ReportsPage() {
  const { id: clientId } = useParams<{ id: string }>();
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [showBuilder, setShowBuilder] = useState(false);
  const [reportName, setReportName] = useState("");
  const [selectedMetrics, setSelectedMetrics] = useState(["spend", "roas", "conversions", "ctr"]);
  const [selectedPlatforms, setSelectedPlatforms] = useState(["google", "meta"]);
  const [copiedUrl, setCopiedUrl] = useState<string | null>(null);

  const range = getDateRange("30d");

  const fetchReports = async () => {
    setLoading(true);
    try {
      const data = await reportsApi.list(clientId);
      setReports(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchReports(); }, [clientId]);

  const toggleMetric = (key: string) => {
    setSelectedMetrics((prev) =>
      prev.includes(key) ? prev.filter((m) => m !== key) : [...prev, key]
    );
  };

  const handleCreate = async () => {
    if (!reportName.trim()) { toast.error("Ingresá un nombre para el reporte"); return; }
    setCreating(true);
    try {
      await reportsApi.create({
        client_id: clientId,
        name: reportName,
        config: {
          metrics: selectedMetrics,
          date_range: { start: dateToParam(range.start), end: dateToParam(range.end) },
          platforms: selectedPlatforms,
        },
      });
      toast.success("Reporte creado");
      setShowBuilder(false);
      setReportName("");
      fetchReports();
    } catch {
      toast.error("Error al crear reporte");
    } finally {
      setCreating(false);
    }
  };

  const handleShare = async (report: Report) => {
    try {
      const { share_url } = await reportsApi.share(report.id);
      await navigator.clipboard.writeText(share_url);
      setCopiedUrl(report.id);
      toast.success("Link copiado al portapapeles (válido 30 días)");
      setTimeout(() => setCopiedUrl(null), 3000);
    } catch {
      toast.error("Error al compartir");
    }
  };

  const handleExportPdf = (report: Report) => {
    const token = getAccessToken();
    window.open(`${process.env.NEXT_PUBLIC_API_URL}/reports/${report.id}/export/pdf`, "_blank");
  };

  const handleExportCsv = (report: Report) => {
    window.open(`${process.env.NEXT_PUBLIC_API_URL}/reports/${report.id}/export/csv`, "_blank");
  };

  const handleDelete = async (report: Report) => {
    if (!confirm(`¿Eliminár "${report.name}"?`)) return;
    try {
      await reportsApi.delete(report.id);
      setReports((prev) => prev.filter((r) => r.id !== report.id));
      toast.success("Reporte eliminado");
    } catch {
      toast.error("Error al eliminar");
    }
  };

  return (
    <div>
      <PageHeader
        title="Reportes"
        subtitle={`${reports.length} reporte${reports.length !== 1 ? "s" : ""} guardado${reports.length !== 1 ? "s" : ""}`}
        actions={
          <button
            onClick={() => setShowBuilder(!showBuilder)}
            className="flex items-center gap-2 px-4 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors"
          >
            <Plus size={16} />
            Nuevo reporte
          </button>
        }
      />

      {/* Builder */}
      {showBuilder && (
        <div className="bg-white rounded-2xl border border-gray-200 p-6 mb-6">
          <h3 className="font-semibold text-pti-dark mb-4">Constructor de reporte</h3>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-1.5">Nombre del reporte *</label>
                <input
                  value={reportName}
                  onChange={(e) => setReportName(e.target.value)}
                  placeholder="ej: Reporte Mensual — Abril 2025"
                  className="w-full px-4 py-3 rounded-xl border border-gray-200 text-sm outline-none focus:border-pti-gold focus:ring-2 focus:ring-pti-gold/20 transition-all"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-600 mb-2">Plataformas</label>
                <div className="flex gap-2">
                  {["google", "meta", "excel"].map((p) => (
                    <label key={p} className="flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={selectedPlatforms.includes(p)}
                        onChange={() =>
                          setSelectedPlatforms((prev) =>
                            prev.includes(p) ? prev.filter((x) => x !== p) : [...prev, p]
                          )
                        }
                        className="accent-pti-gold"
                      />
                      <span className="text-sm text-gray-700 capitalize">{p}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-600 mb-2">Métricas a incluir</label>
              <div className="grid grid-cols-2 gap-2">
                {ALL_METRICS.map((m) => (
                  <label key={m.key} className="flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={selectedMetrics.includes(m.key)}
                      onChange={() => toggleMetric(m.key)}
                      className="accent-pti-gold"
                    />
                    <span className="text-sm text-gray-700">{m.label}</span>
                  </label>
                ))}
              </div>
            </div>
          </div>
          <div className="flex gap-3 mt-5">
            <button
              onClick={() => setShowBuilder(false)}
              className="px-4 py-2.5 border border-gray-200 text-gray-600 rounded-xl text-sm font-medium hover:border-gray-300 transition-colors"
            >
              Cancelar
            </button>
            <button
              onClick={handleCreate}
              disabled={creating}
              className="px-6 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors disabled:opacity-60"
            >
              {creating ? "Guardando…" : "Guardar reporte"}
            </button>
          </div>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Cargando reportes…" className="mt-16" />
      ) : reports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="Sin reportes"
          description="Creá tu primer reporte para exportar y compartir datos con el cliente"
          action={
            <button
              onClick={() => setShowBuilder(true)}
              className="px-4 py-2 bg-pti-dark text-white rounded-lg text-sm font-semibold hover:bg-pti-medium transition-colors"
            >
              Crear reporte
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {reports.map((report) => (
            <ReportCard
              key={report.id}
              report={report}
              onShare={() => handleShare(report)}
              onExportPdf={() => handleExportPdf(report)}
              onExportCsv={() => handleExportCsv(report)}
              onDelete={() => handleDelete(report)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
