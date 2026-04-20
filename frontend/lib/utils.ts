import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { format, subDays, startOfMonth, endOfMonth, subMonths } from "date-fns";
import { es } from "date-fns/locale";
import type { DatePreset, DateRange } from "@/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(value: number, currency = "USD"): string {
  return new Intl.NumberFormat("es-AR", {
    style: "currency",
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatNumber(value: number, decimals = 0): string {
  return new Intl.NumberFormat("es-AR", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatPercent(value: number, decimals = 2): string {
  return `${formatNumber(value, decimals)}%`;
}

export function formatROAS(value: number): string {
  return `${formatNumber(value, 2)}x`;
}

export function formatCompact(value: number): string {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return formatNumber(value);
}

export function formatDate(dateStr: string): string {
  return format(new Date(dateStr), "dd MMM yyyy", { locale: es });
}

export function formatDateShort(dateStr: string): string {
  return format(new Date(dateStr), "dd/MM", { locale: es });
}

export function getDateRange(preset: DatePreset): DateRange {
  const today = new Date();
  switch (preset) {
    case "today":
      return { start: today, end: today };
    case "yesterday": {
      const y = subDays(today, 1);
      return { start: y, end: y };
    }
    case "7d":
      return { start: subDays(today, 6), end: today };
    case "30d":
      return { start: subDays(today, 29), end: today };
    case "this_month":
      return { start: startOfMonth(today), end: today };
    case "last_month": {
      const last = subMonths(today, 1);
      return { start: startOfMonth(last), end: endOfMonth(last) };
    }
    default:
      return { start: subDays(today, 29), end: today };
  }
}

export function dateToParam(d: Date): string {
  return format(d, "yyyy-MM-dd");
}

export function deltaColor(value?: number): string {
  if (value === undefined || value === null) return "text-gray-500";
  return value >= 0 ? "text-pti-green" : "text-pti-red";
}

export function deltaSign(value?: number): string {
  if (value === undefined || value === null) return "";
  return value >= 0 ? "↑" : "↓";
}

export function formatDelta(value?: number, unit = "%"): string {
  if (value === undefined || value === null) return "—";
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(1)}${unit}`;
}

export function platformColor(platform: string): string {
  switch (platform?.toLowerCase()) {
    case "google": return "#378ADD";
    case "meta": return "#7F77DD";
    case "excel": return "#2D7D46";
    case "sheets": return "#0F9D58";
    default: return "#94a3b8";
  }
}

export function platformLabel(platform: string): string {
  switch (platform?.toLowerCase()) {
    case "google": return "Google Ads";
    case "meta": return "Meta Ads";
    case "excel": return "Excel Import";
    case "sheets": return "Google Sheets";
    default: return platform;
  }
}

export function statusColor(status: string): { bg: string; text: string } {
  switch (status?.toLowerCase()) {
    case "active": return { bg: "bg-emerald-100", text: "text-emerald-700" };
    case "paused": return { bg: "bg-amber-100", text: "text-amber-700" };
    case "removed":
    case "ended": return { bg: "bg-gray-100", text: "text-gray-500" };
    default: return { bg: "bg-gray-100", text: "text-gray-500" };
  }
}

export function impactColor(impact: string): string {
  switch (impact) {
    case "high": return "bg-red-100 text-red-700";
    case "medium": return "bg-amber-100 text-amber-700";
    case "low": return "bg-blue-100 text-blue-700";
    default: return "bg-gray-100 text-gray-600";
  }
}

export function priorityColor(priority: string): string {
  switch (priority) {
    case "high": return "text-pti-red";
    case "medium": return "text-amber-600";
    case "low": return "text-blue-600";
    default: return "text-gray-500";
  }
}

export function truncate(str: string, n: number): string {
  return str.length > n ? str.slice(0, n - 1) + "…" : str;
}

export function getMetricValue(
  summary: Record<string, number>,
  metric: string
): number {
  const map: Record<string, string> = {
    spend: "total_spend",
    roas: "roas",
    conversions: "conversions",
    ctr: "ctr",
    impressions: "impressions",
    clicks: "clicks",
  };
  return summary[map[metric] || metric] ?? 0;
}
