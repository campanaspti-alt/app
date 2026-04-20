"use client";
import { useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend,
} from "recharts";
import { cn, formatDateShort, formatCompact, formatCurrency, formatPercent } from "@/lib/utils";
import type { TimeseriesPoint } from "@/types";

const METRICS = [
  { value: "spend", label: "Gasto" },
  { value: "roas", label: "ROAS" },
  { value: "conversions", label: "Conversiones" },
  { value: "ctr", label: "CTR" },
  { value: "impressions", label: "Impresiones" },
  { value: "clicks", label: "Clics" },
];

interface Props {
  data: TimeseriesPoint[];
  loading?: boolean;
  onMetricChange?: (metric: string) => void;
  currentMetric?: string;
}

function formatValue(value: number, metric: string): string {
  if (metric === "spend") return formatCurrency(value);
  if (metric === "roas") return `${value.toFixed(2)}x`;
  if (metric === "ctr") return formatPercent(value);
  return formatCompact(value);
}

const CustomTooltip = ({ active, payload, label, metric }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-3 text-xs">
      <p className="text-gray-500 mb-2 font-medium">{label}</p>
      {payload.map((entry: any) => (
        <div key={entry.dataKey} className="flex items-center gap-2 mb-1">
          <span className="w-2 h-2 rounded-full" style={{ background: entry.color }} />
          <span className="capitalize text-gray-600">{entry.dataKey}</span>
          <span className="font-semibold text-gray-900 ml-auto pl-4">
            {formatValue(entry.value, metric)}
          </span>
        </div>
      ))}
    </div>
  );
};

export default function TimeseriesChart({ data, loading, onMetricChange, currentMetric = "spend" }: Props) {
  const [metric, setMetric] = useState(currentMetric);

  const handleMetric = (m: string) => {
    setMetric(m);
    onMetricChange?.(m);
  };

  const hasGoogle = data.some((d) => d.google !== undefined && d.google !== null);
  const hasMeta = data.some((d) => d.meta !== undefined && d.meta !== null);
  const hasExcel = data.some((d) => d.excel !== undefined && d.excel !== null);

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-pti-dark text-sm">Evolución de métricas</h3>
        <div className="flex items-center gap-1 bg-gray-100 rounded-lg p-0.5">
          {METRICS.map((m) => (
            <button
              key={m.value}
              onClick={() => handleMetric(m.value)}
              className={cn(
                "px-3 py-1.5 rounded-md text-xs font-medium transition-colors",
                metric === m.value
                  ? "bg-white text-pti-dark shadow-sm"
                  : "text-gray-500 hover:text-gray-700"
              )}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="h-56 flex items-center justify-center text-gray-400 text-sm">Cargando…</div>
      ) : (
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={data} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis
              dataKey="date"
              tickFormatter={formatDateShort}
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tickFormatter={(v) => formatCompact(v)}
              tick={{ fontSize: 11, fill: "#94a3b8" }}
              axisLine={false}
              tickLine={false}
              width={50}
            />
            <Tooltip content={<CustomTooltip metric={metric} />} />
            {hasGoogle && (
              <Line
                type="monotone"
                dataKey="google"
                name="google"
                stroke="#378ADD"
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4 }}
              />
            )}
            {hasMeta && (
              <Line
                type="monotone"
                dataKey="meta"
                name="meta"
                stroke="#7F77DD"
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4 }}
              />
            )}
            {hasExcel && (
              <Line
                type="monotone"
                dataKey="excel"
                name="excel"
                stroke="#2D7D46"
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4 }}
                strokeDasharray="4 2"
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
