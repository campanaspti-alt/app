"use client";
import { useState, useEffect, useCallback } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { DollarSign, TrendingUp, ShoppingCart, MousePointer } from "lucide-react";
import toast from "react-hot-toast";
import { dashboardApi } from "@/lib/api";
import { getDateRange, dateToParam, formatCurrency, formatROAS, formatPercent, formatCompact } from "@/lib/utils";
import type { DashboardSummary, TimeseriesPoint, Campaign, Alert } from "@/types";
import KPICard from "@/components/dashboard/KPICard";
import TimeseriesChart from "@/components/dashboard/TimeseriesChart";
import AlertBanner from "@/components/dashboard/AlertBanner";
import ConversionFunnel from "@/components/dashboard/ConversionFunnel";
import TopPerformers from "@/components/dashboard/TopPerformers";
import CampaignTable from "@/components/dashboard/CampaignTable";
import LoadingSpinner from "@/components/shared/LoadingSpinner";

export default function DashboardPage() {
  const { id: clientId } = useParams<{ id: string }>();

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [timeseries, setTimeseries] = useState<TimeseriesPoint[]>([]);
  const [topCampaigns, setTopCampaigns] = useState<Campaign[]>([]);
  const [topPerformers, setTopPerformers] = useState<Campaign[]>([]);
  const [lowPerformers, setLowPerformers] = useState<Campaign[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [metric, setMetric] = useState("spend");

  const range = getDateRange("30d");
  const start = dateToParam(range.start);
  const end = dateToParam(range.end);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [sum, ts, top, performers, low, als] = await Promise.all([
        dashboardApi.summary(clientId, start, end),
        dashboardApi.timeseries(clientId, start, end, metric),
        dashboardApi.summary(clientId, start, end), // reuse for platform breakdown
        dashboardApi.topPerformers(clientId, "roas", 3, start, end),
        dashboardApi.lowPerformers(clientId, "roas", 3, start, end),
        dashboardApi.alerts(clientId),
      ]);
      setSummary(sum);
      setTimeseries(ts);
      setTopPerformers(performers as unknown as Campaign[]);
      setLowPerformers(low as unknown as Campaign[]);
      setAlerts(als);
    } catch {
      toast.error("Error al cargar datos del dashboard");
    } finally {
      setLoading(false);
    }
  }, [clientId, start, end, metric]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleMetricChange = async (m: string) => {
    setMetric(m);
    try {
      const ts = await dashboardApi.timeseries(clientId, start, end, m);
      setTimeseries(ts);
    } catch {}
  };

  if (loading) {
    return <LoadingSpinner size="lg" label="Cargando dashboard…" className="mt-24" />;
  }

  if (!summary) return null;

  return (
    <div className="space-y-6">
      {alerts.length > 0 && <AlertBanner alerts={alerts} />}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          label="Gasto total"
          value={formatCurrency(summary.total_spend)}
          delta={summary.vs_previous.spend_delta_pct}
          byPlatform={summary.by_platform}
          metricKey="spend"
          formatPlatformValue={(v) => formatCurrency(v)}
          icon={<DollarSign size={16} />}
        />
        <KPICard
          label="ROAS"
          value={formatROAS(summary.roas)}
          delta={summary.vs_previous.roas_delta}
          deltaUnit="x"
          byPlatform={summary.by_platform}
          metricKey="roas"
          formatPlatformValue={(v) => `${v.toFixed(2)}x`}
          icon={<TrendingUp size={16} />}
          highlight
        />
        <KPICard
          label="Conversiones"
          value={formatCompact(summary.conversions)}
          delta={summary.vs_previous.conversions_delta_pct}
          byPlatform={summary.by_platform}
          metricKey="conversions"
          formatPlatformValue={(v) => formatCompact(v)}
          icon={<ShoppingCart size={16} />}
        />
        <KPICard
          label="CTR"
          value={formatPercent(summary.ctr)}
          delta={summary.vs_previous.ctr_delta}
          deltaUnit="%"
          byPlatform={summary.by_platform}
          metricKey="ctr"
          formatPlatformValue={(v) => formatPercent(v)}
          icon={<MousePointer size={16} />}
        />
      </div>

      {/* Timeseries */}
      <TimeseriesChart
        data={timeseries}
        onMetricChange={handleMetricChange}
        currentMetric={metric}
      />

      {/* Grid: top campaigns + funnel */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-semibold text-pti-dark text-sm">Campañas principales</h3>
            <Link
              href={`/clients/${clientId}/campaigns`}
              className="text-xs text-pti-gold hover:underline"
            >
              Ver todas →
            </Link>
          </div>
          <CampaignTable
            campaigns={topCampaigns.slice(0, 5)}
            total={topCampaigns.length}
            page={1}
            pages={1}
            clientId={clientId}
            compact
          />
        </div>
        <ConversionFunnel
          impressions={summary.impressions}
          clicks={summary.clicks}
          addToCart={summary.add_to_cart}
          checkoutInitiated={summary.checkout_initiated}
          purchases={summary.purchases}
        />
      </div>

      {/* Top & Low performers + AI panel */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <TopPerformers campaigns={topPerformers} clientId={clientId} title="Mejores campañas" type="top" />
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-pti-gold font-bold text-lg">●</span>
            <h3 className="font-semibold text-pti-dark text-sm">Análisis IA</h3>
          </div>
          <p className="text-sm text-gray-600 mb-4">
            Generá un análisis de performance con recomendaciones específicas para este período.
          </p>
          <Link
            href={`/clients/${clientId}/ai-insights`}
            className="flex items-center justify-center gap-2 w-full py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors"
          >
            Generar análisis completo →
          </Link>
        </div>
      </div>
    </div>
  );
}
