"use client";
import { useState } from "react";
import { useParams } from "next/navigation";
import { Sparkles, AlertTriangle, Info, XCircle, Clock, RefreshCw } from "lucide-react";
import toast from "react-hot-toast";
import { aiApi } from "@/lib/api";
import { getDateRange, dateToParam, formatDate } from "@/lib/utils";
import type { AIInsightsResponse } from "@/types";
import AILoader from "@/components/ai/AILoader";
import InsightCard from "@/components/ai/InsightCard";
import RecommendationList from "@/components/ai/RecommendationList";
import PageHeader from "@/components/layout/PageHeader";

const ALERT_CFG = {
  warning: { icon: AlertTriangle, cls: "bg-amber-50 border-amber-200 text-amber-800" },
  danger: { icon: XCircle, cls: "bg-red-50 border-red-200 text-red-800" },
  info: { icon: Info, cls: "bg-blue-50 border-blue-200 text-blue-800" },
};

export default function AIInsightsPage() {
  const { id: clientId } = useParams<{ id: string }>();
  const [insights, setInsights] = useState<AIInsightsResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const range = getDateRange("30d");

  const generate = async () => {
    setLoading(true);
    setInsights(null);
    try {
      const result = await aiApi.insights(clientId, {
        start_date: dateToParam(range.start) as unknown as Date,
        end_date: dateToParam(range.end) as unknown as Date,
      });
      setInsights(result);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al generar análisis");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Análisis IA"
        subtitle="Análisis de performance generado por Claude de Anthropic"
        actions={
          <button
            onClick={generate}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2.5 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors disabled:opacity-60"
          >
            {loading ? <RefreshCw size={15} className="animate-spin" /> : <Sparkles size={15} />}
            {insights ? "Regenerar análisis" : "Generar análisis"}
          </button>
        }
      />

      {loading && <AILoader />}

      {!loading && !insights && (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <div className="w-20 h-20 rounded-2xl bg-pti-gold/10 flex items-center justify-center mb-5">
            <Sparkles size={32} className="text-pti-gold" />
          </div>
          <h3 className="text-lg font-semibold text-gray-800 mb-2">Análisis IA disponible</h3>
          <p className="text-sm text-gray-500 max-w-sm mb-6">
            Claude analizará las métricas del período y generará insights, recomendaciones y alertas específicas para este cliente.
          </p>
          <button
            onClick={generate}
            className="flex items-center gap-2 px-6 py-3 bg-pti-dark text-white rounded-xl font-semibold text-sm hover:bg-pti-medium transition-colors"
          >
            <Sparkles size={16} />
            Generar análisis
          </button>
        </div>
      )}

      {insights && !loading && (
        <div className="space-y-6">
          {/* Header info */}
          <div className="flex items-center gap-2 text-xs text-gray-500">
            <Clock size={12} />
            Generado {formatDate(insights.generated_at)}
            {insights.cached && <span className="text-pti-gold">(caché)</span>}
          </div>

          {/* Summary */}
          <div className="bg-pti-dark rounded-2xl p-6 text-white">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-pti-gold text-lg font-bold">●</span>
              <span className="font-semibold text-sm uppercase tracking-wider text-pti-gold">Resumen ejecutivo</span>
            </div>
            <p className="text-white/90 leading-relaxed">{insights.summary}</p>
          </div>

          {/* AI Alerts */}
          {insights.alerts?.length > 0 && (
            <div>
              <h3 className="font-semibold text-pti-dark mb-3 text-sm">Alertas detectadas</h3>
              <div className="space-y-2">
                {insights.alerts.map((alert, i) => {
                  const cfg = ALERT_CFG[alert.type as keyof typeof ALERT_CFG] ?? ALERT_CFG.info;
                  const Icon = cfg.icon;
                  return (
                    <div key={i} className={`flex items-start gap-3 border rounded-xl px-4 py-3 ${cfg.cls}`}>
                      <Icon size={15} className="flex-shrink-0 mt-0.5" />
                      <p className="text-sm">
                        {alert.message}
                        {alert.campaign && <span className="font-medium"> — {alert.campaign}</span>}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Insights grid */}
          {insights.top_insights?.length > 0 && (
            <div>
              <h3 className="font-semibold text-pti-dark mb-3 text-sm">Insights destacados</h3>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {insights.top_insights.map((ins, i) => (
                  <InsightCard key={i} insight={ins} />
                ))}
              </div>
            </div>
          )}

          {/* Recommendations */}
          {insights.recommendations?.length > 0 && (
            <div>
              <h3 className="font-semibold text-pti-dark mb-3 text-sm">Recomendaciones</h3>
              <RecommendationList recommendations={insights.recommendations} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
