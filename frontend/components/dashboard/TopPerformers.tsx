"use client";
import Link from "next/link";
import { TrendingUp, TrendingDown } from "lucide-react";
import { cn, formatCurrency, formatROAS } from "@/lib/utils";
import PlatformChip from "@/components/ui/PlatformChip";
import type { Campaign } from "@/types";

interface Props {
  campaigns: Campaign[];
  clientId: string;
  title?: string;
  type?: "top" | "low";
}

export default function TopPerformers({ campaigns, clientId, title = "Top performers", type = "top" }: Props) {
  const Icon = type === "top" ? TrendingUp : TrendingDown;
  const iconColor = type === "top" ? "text-pti-green" : "text-pti-red";

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center gap-2 mb-4">
        <Icon size={16} className={iconColor} />
        <h3 className="font-semibold text-pti-dark text-sm">{title}</h3>
      </div>

      {campaigns.length === 0 ? (
        <p className="text-xs text-gray-400 text-center py-6">Sin datos</p>
      ) : (
        <div className="space-y-3">
          {campaigns.map((c, i) => (
            <div key={c.id} className="flex items-center gap-3">
              <span className={cn("w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0",
                i === 0 ? "bg-pti-gold/20 text-pti-gold" : "bg-gray-100 text-gray-500"
              )}>
                {i + 1}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-gray-800 truncate">{c.name}</p>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <PlatformChip platform={c.platform ?? ""} />
                  <span className="text-xs text-gray-400">{formatCurrency(c.spend ?? 0)}</span>
                </div>
              </div>
              <div className="text-right flex-shrink-0">
                <p className={cn("text-sm font-bold", type === "top" ? "text-pti-green" : "text-pti-red")}>
                  {formatROAS(c.roas ?? 0)}
                </p>
                <p className="text-xs text-gray-400">ROAS</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
