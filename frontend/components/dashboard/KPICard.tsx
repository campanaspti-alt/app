"use client";
import { cn } from "@/lib/utils";
import DeltaBadge from "@/components/ui/DeltaBadge";
import type { PlatformMetrics } from "@/types";

interface Props {
  label: string;
  value: string;
  delta?: number;
  deltaUnit?: string;
  byPlatform?: Record<string, PlatformMetrics>;
  metricKey?: keyof PlatformMetrics;
  formatPlatformValue?: (v: number) => string;
  icon?: React.ReactNode;
  highlight?: boolean;
}

const PLATFORM_STYLES: Record<string, { color: string; bg: string; label: string }> = {
  google: { color: "text-[#378ADD]", bg: "bg-blue-50", label: "G" },
  meta: { color: "text-[#7F77DD]", bg: "bg-purple-50", label: "M" },
  excel: { color: "text-emerald-600", bg: "bg-emerald-50", label: "XL" },
  sheets: { color: "text-teal-600", bg: "bg-teal-50", label: "GS" },
};

export default function KPICard({
  label,
  value,
  delta,
  deltaUnit = "%",
  byPlatform,
  metricKey,
  formatPlatformValue,
  icon,
  highlight,
}: Props) {
  return (
    <div
      className={cn(
        "bg-white rounded-xl border p-5 flex flex-col gap-3",
        highlight ? "border-pti-gold shadow-sm" : "border-gray-200"
      )}
    >
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">{label}</p>
        {icon && <span className="text-gray-400">{icon}</span>}
      </div>

      <div className="flex items-end justify-between">
        <p className="text-2xl font-bold text-pti-dark">{value}</p>
        {delta !== undefined && <DeltaBadge value={delta} unit={deltaUnit} />}
      </div>

      {byPlatform && metricKey && (
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(byPlatform).map(([plt, m]) => {
            const cfg = PLATFORM_STYLES[plt];
            if (!cfg) return null;
            const val = m[metricKey] ?? 0;
            if (val === 0) return null;
            return (
              <span
                key={plt}
                className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium", cfg.bg, cfg.color)}
              >
                {cfg.label} {formatPlatformValue ? formatPlatformValue(val as number) : val}
              </span>
            );
          })}
        </div>
      )}
    </div>
  );
}
