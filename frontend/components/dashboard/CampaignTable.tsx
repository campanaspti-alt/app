"use client";
import Link from "next/link";
import { ArrowUpDown, ArrowUp, ArrowDown } from "lucide-react";
import { cn, formatCurrency, formatROAS, formatPercent, formatCompact } from "@/lib/utils";
import PlatformChip from "@/components/ui/PlatformChip";
import StatusPill from "@/components/ui/StatusPill";
import type { Campaign } from "@/types";

interface SortConfig { key: string; order: "asc" | "desc" }

interface Props {
  campaigns: Campaign[];
  total: number;
  page: number;
  pages: number;
  sort?: SortConfig;
  onSort?: (key: string) => void;
  onPage?: (p: number) => void;
  clientId: string;
  compact?: boolean;
}

const COLS = [
  { key: "name", label: "Campaña", sortable: false },
  { key: "platform", label: "Plataforma", sortable: false },
  { key: "status", label: "Estado", sortable: false },
  { key: "spend", label: "Gasto", sortable: true },
  { key: "roas", label: "ROAS", sortable: true },
  { key: "conversions", label: "Conv.", sortable: true },
  { key: "ctr", label: "CTR", sortable: true },
  { key: "cpc", label: "CPC", sortable: true },
];

function SortIcon({ col, sort }: { col: string; sort?: SortConfig }) {
  if (!sort || sort.key !== col) return <ArrowUpDown size={12} className="text-gray-300" />;
  return sort.order === "asc"
    ? <ArrowUp size={12} className="text-pti-gold" />
    : <ArrowDown size={12} className="text-pti-gold" />;
}

export default function CampaignTable({ campaigns, total, page, pages, sort, onSort, onPage, clientId, compact }: Props) {
  const cols = compact ? COLS.slice(0, 5) : COLS;

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-gray-100 bg-gray-50">
              {cols.map((col) => (
                <th
                  key={col.key}
                  className={cn(
                    "px-4 py-3 text-left font-semibold text-gray-500 uppercase tracking-wider",
                    col.sortable && "cursor-pointer hover:text-pti-dark select-none"
                  )}
                  onClick={() => col.sortable && onSort?.(col.key)}
                >
                  <div className="flex items-center gap-1">
                    {col.label}
                    {col.sortable && <SortIcon col={col.key} sort={sort} />}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {campaigns.length === 0 && (
              <tr>
                <td colSpan={cols.length} className="text-center py-10 text-gray-400">
                  Sin campañas en este período
                </td>
              </tr>
            )}
            {campaigns.map((c) => (
              <tr key={c.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3">
                  <p className="font-medium text-gray-800 max-w-48 truncate">{c.name}</p>
                  {c.objective && (
                    <p className="text-gray-400 text-xs mt-0.5">{c.objective}</p>
                  )}
                </td>
                <td className="px-4 py-3">
                  <PlatformChip platform={c.platform ?? ""} />
                </td>
                <td className="px-4 py-3">
                  <StatusPill status={c.status} />
                </td>
                <td className="px-4 py-3 font-semibold text-gray-800">
                  {formatCurrency(c.spend ?? 0)}
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className={cn("font-semibold", (c.roas ?? 0) >= 2 ? "text-pti-green" : "text-pti-red")}>
                      {formatROAS(c.roas ?? 0)}
                    </span>
                    <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className={cn("h-full rounded-full", (c.roas ?? 0) >= 2 ? "bg-pti-green" : "bg-pti-red")}
                        style={{ width: `${Math.min(100, ((c.roas ?? 0) / 8) * 100)}%` }}
                      />
                    </div>
                  </div>
                </td>
                {!compact && (
                  <>
                    <td className="px-4 py-3 text-gray-700">{formatCompact(c.conversions ?? 0)}</td>
                    <td className="px-4 py-3 text-gray-700">{formatPercent(c.ctr ?? 0)}</td>
                    <td className="px-4 py-3 text-gray-700">{formatCurrency(c.cpc ?? 0)}</td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {!compact && pages > 1 && (
        <div className="flex items-center justify-between px-4 py-3 border-t border-gray-100">
          <p className="text-xs text-gray-500">{total} campañas</p>
          <div className="flex items-center gap-1">
            <button
              disabled={page <= 1}
              onClick={() => onPage?.(page - 1)}
              className="px-3 py-1.5 text-xs rounded-lg border border-gray-200 disabled:opacity-40 hover:border-pti-gold hover:text-pti-gold transition-colors"
            >
              Anterior
            </button>
            <span className="text-xs text-gray-500 px-2">
              {page} / {pages}
            </span>
            <button
              disabled={page >= pages}
              onClick={() => onPage?.(page + 1)}
              className="px-3 py-1.5 text-xs rounded-lg border border-gray-200 disabled:opacity-40 hover:border-pti-gold hover:text-pti-gold transition-colors"
            >
              Siguiente
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
