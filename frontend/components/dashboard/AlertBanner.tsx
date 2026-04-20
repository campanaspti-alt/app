"use client";
import { useState } from "react";
import { AlertTriangle, Info, XCircle, ChevronDown, ChevronUp, X } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Alert } from "@/types";

const CONFIG = {
  warning: { icon: AlertTriangle, bg: "bg-amber-50", border: "border-amber-200", text: "text-amber-800", iconColor: "text-amber-500" },
  danger: { icon: XCircle, bg: "bg-red-50", border: "border-red-200", text: "text-red-800", iconColor: "text-red-500" },
  info: { icon: Info, bg: "bg-blue-50", border: "border-blue-200", text: "text-blue-800", iconColor: "text-blue-500" },
};

interface Props {
  alerts: Alert[];
}

export default function AlertBanner({ alerts }: Props) {
  const [expanded, setExpanded] = useState(true);
  const [dismissed, setDismissed] = useState(false);

  if (!alerts.length || dismissed) return null;

  const primary = alerts[0];
  const cfg = CONFIG[primary.type] ?? CONFIG.info;
  const Icon = cfg.icon;

  return (
    <div className={cn("rounded-xl border mb-5 overflow-hidden", cfg.bg, cfg.border)}>
      <div className="flex items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <Icon size={16} className={cfg.iconColor} />
          <span className={cn("text-sm font-medium", cfg.text)}>
            {alerts.length === 1 ? primary.message : `${alerts.length} alertas activas`}
          </span>
          {primary.campaign_name && (
            <span className="text-xs text-gray-500">— {primary.campaign_name}</span>
          )}
        </div>
        <div className="flex items-center gap-1">
          {alerts.length > 1 && (
            <button
              onClick={() => setExpanded(!expanded)}
              className={cn("p-1 rounded hover:bg-black/5 transition-colors", cfg.text)}
            >
              {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            </button>
          )}
          <button
            onClick={() => setDismissed(true)}
            className={cn("p-1 rounded hover:bg-black/5 transition-colors", cfg.text)}
          >
            <X size={14} />
          </button>
        </div>
      </div>

      {expanded && alerts.length > 1 && (
        <div className="border-t border-current/10 px-4 py-2 space-y-1.5">
          {alerts.slice(1).map((alert, i) => {
            const c = CONFIG[alert.type] ?? CONFIG.info;
            const I = c.icon;
            return (
              <div key={i} className="flex items-start gap-2">
                <I size={13} className={c.iconColor} />
                <p className={cn("text-xs", c.text)}>
                  {alert.message}
                  {alert.campaign_name && (
                    <span className="text-gray-500"> — {alert.campaign_name}</span>
                  )}
                </p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
