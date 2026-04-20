"use client";
import { ArrowRight } from "lucide-react";
import { cn, priorityColor } from "@/lib/utils";
import type { AIRecommendation } from "@/types";

const PRIORITY_LABELS: Record<string, string> = { high: "Alta", medium: "Media", low: "Baja" };

interface Props {
  recommendations: AIRecommendation[];
}

export default function RecommendationList({ recommendations }: Props) {
  return (
    <div className="space-y-3">
      {recommendations.map((rec, i) => (
        <div key={i} className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-start gap-3">
            <div className="w-7 h-7 rounded-lg bg-pti-gold/10 flex items-center justify-center flex-shrink-0 mt-0.5">
              <ArrowRight size={14} className="text-pti-gold" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <p className="font-semibold text-gray-900 text-sm">{rec.action}</p>
                <span className={cn("text-xs font-medium", priorityColor(rec.priority))}>
                  Prioridad {PRIORITY_LABELS[rec.priority] ?? rec.priority}
                </span>
              </div>
              <p className="text-xs text-gray-600 mb-1">{rec.reason}</p>
              {rec.expected_impact && (
                <p className="text-xs text-pti-green font-medium">
                  Impacto esperado: {rec.expected_impact}
                </p>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
