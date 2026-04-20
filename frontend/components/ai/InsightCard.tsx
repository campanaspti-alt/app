"use client";
import { cn, impactColor } from "@/lib/utils";
import type { AIInsight } from "@/types";

const IMPACT_LABELS: Record<string, string> = { high: "Alto", medium: "Medio", low: "Bajo" };

interface Props {
  insight: AIInsight;
}

export default function InsightCard({ insight }: Props) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 hover:border-pti-gold/50 transition-colors">
      <div className="flex items-start justify-between gap-3 mb-2">
        <h4 className="font-semibold text-gray-900 text-sm">{insight.title}</h4>
        <span className={cn("px-2 py-0.5 rounded-full text-xs font-semibold flex-shrink-0", impactColor(insight.impact))}>
          {IMPACT_LABELS[insight.impact] ?? insight.impact}
        </span>
      </div>
      <p className="text-sm text-gray-600 leading-relaxed">{insight.description}</p>
    </div>
  );
}
