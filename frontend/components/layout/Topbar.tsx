"use client";
import { useState } from "react";
import { Bell, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";
import { COUNTRY_FLAGS } from "@/types";
import DateRangePicker from "@/components/ui/DateRangePicker";
import type { DateRange } from "@/types";

interface Props {
  clientName?: string;
  clientCountry?: string;
  dateRange: DateRange;
  platform: string;
  alertCount?: number;
  syncing?: boolean;
  onDateChange: (range: DateRange, start: string, end: string) => void;
  onPlatformChange: (p: string) => void;
  onSync?: () => void;
  lastSync?: string;
}

const PLATFORMS = [
  { value: "all", label: "Todas" },
  { value: "google", label: "Google Ads" },
  { value: "meta", label: "Meta Ads" },
];

export default function Topbar({
  clientName,
  clientCountry,
  dateRange,
  platform,
  alertCount = 0,
  syncing,
  onDateChange,
  onPlatformChange,
  onSync,
  lastSync,
}: Props) {
  const flag = clientCountry ? (COUNTRY_FLAGS[clientCountry] ?? "🌎") : "";

  return (
    <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-5 flex-shrink-0 gap-4">
      {/* Client info */}
      <div className="flex items-center gap-2 min-w-0">
        {clientName && (
          <>
            <span className="text-lg">{flag}</span>
            <h1 className="font-semibold text-gray-900 text-sm truncate">{clientName}</h1>
          </>
        )}
      </div>

      {/* Controls */}
      <div className="flex items-center gap-3 flex-shrink-0">
        {/* Platform selector */}
        <div className="flex items-center bg-gray-100 rounded-lg p-0.5 text-xs">
          {PLATFORMS.map((p) => (
            <button
              key={p.value}
              onClick={() => onPlatformChange(p.value)}
              className={cn(
                "px-3 py-1.5 rounded-md font-medium transition-colors",
                platform === p.value
                  ? "bg-white text-pti-dark shadow-sm"
                  : "text-gray-500 hover:text-gray-700"
              )}
            >
              {p.label}
            </button>
          ))}
        </div>

        {/* Date picker */}
        <DateRangePicker value={dateRange} onChange={onDateChange} />

        {/* Sync */}
        {onSync && (
          <button
            onClick={onSync}
            disabled={syncing}
            className={cn(
              "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-gray-200 text-gray-600 hover:border-pti-gold hover:text-pti-gold transition-colors",
              syncing && "opacity-60"
            )}
          >
            <RefreshCw size={12} className={cn(syncing && "animate-spin")} />
            {syncing ? "Sincronizando…" : "Sync"}
          </button>
        )}

        {/* Alerts */}
        <button className="relative p-2 rounded-lg text-gray-500 hover:text-pti-gold hover:bg-pti-gold/10 transition-colors">
          <Bell size={18} />
          {alertCount > 0 && (
            <span className="absolute top-1 right-1 w-4 h-4 bg-pti-red text-white text-xs rounded-full flex items-center justify-center font-bold">
              {alertCount > 9 ? "9+" : alertCount}
            </span>
          )}
        </button>
      </div>
    </header>
  );
}
