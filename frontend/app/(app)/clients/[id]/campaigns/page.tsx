"use client";
import { useState, useEffect, useCallback } from "react";
import { useParams } from "next/navigation";
import { Download } from "lucide-react";
import toast from "react-hot-toast";
import { campaignsApi } from "@/lib/api";
import { getDateRange, dateToParam } from "@/lib/utils";
import { getAccessToken } from "@/lib/auth";
import type { Campaign, CampaignListResponse } from "@/types";
import CampaignTable from "@/components/dashboard/CampaignTable";
import PageHeader from "@/components/layout/PageHeader";
import LoadingSpinner from "@/components/shared/LoadingSpinner";

const PLATFORMS = ["all", "google", "meta", "excel", "sheets"];
const STATUSES = ["all", "active", "paused", "ended"];

export default function CampaignsPage() {
  const { id: clientId } = useParams<{ id: string }>();
  const [data, setData] = useState<CampaignListResponse>({ items: [], total: 0, page: 1, pages: 1 });
  const [loading, setLoading] = useState(true);
  const [platform, setPlatform] = useState("all");
  const [status, setStatus] = useState("all");
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState({ key: "spend", order: "desc" as "asc" | "desc" });

  const range = getDateRange("30d");
  const start = dateToParam(range.start);
  const end = dateToParam(range.end);

  const fetchCampaigns = useCallback(async () => {
    setLoading(true);
    try {
      const result = await campaignsApi.list(clientId, {
        start, end, platform, status, page,
        sort: sort.key, order: sort.order, limit: 20,
      });
      setData(result);
    } catch {
      toast.error("Error al cargar campañas");
    } finally {
      setLoading(false);
    }
  }, [clientId, start, end, platform, status, page, sort]);

  useEffect(() => { fetchCampaigns(); }, [fetchCampaigns]);

  const handleSort = (key: string) => {
    setSort((prev) => ({
      key,
      order: prev.key === key && prev.order === "desc" ? "asc" : "desc",
    }));
    setPage(1);
  };

  const handleExportCsv = () => {
    const token = getAccessToken();
    const url = `${process.env.NEXT_PUBLIC_API_URL}/campaigns/${clientId}/export/csv?start=${start}&end=${end}&platform=${platform}`;
    const a = document.createElement("a");
    a.href = url;
    a.setAttribute("download", `campanas_${start}_${end}.csv`);
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  return (
    <div>
      <PageHeader
        title="Campañas"
        subtitle={`${data.total} campañas en el período`}
        actions={
          <button
            onClick={handleExportCsv}
            className="flex items-center gap-2 px-4 py-2.5 border border-gray-200 text-gray-700 rounded-xl text-sm font-medium hover:border-pti-gold hover:text-pti-gold transition-colors"
          >
            <Download size={15} />
            Exportar CSV
          </button>
        }
      />

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-5">
        <div className="flex items-center bg-gray-100 rounded-lg p-0.5 text-xs">
          {PLATFORMS.map((p) => (
            <button
              key={p}
              onClick={() => { setPlatform(p); setPage(1); }}
              className={`px-3 py-1.5 rounded-md font-medium transition-colors ${
                platform === p ? "bg-white text-pti-dark shadow-sm" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              {p === "all" ? "Todas" : p.charAt(0).toUpperCase() + p.slice(1)}
            </button>
          ))}
        </div>
        <div className="flex items-center bg-gray-100 rounded-lg p-0.5 text-xs">
          {STATUSES.map((s) => (
            <button
              key={s}
              onClick={() => { setStatus(s); setPage(1); }}
              className={`px-3 py-1.5 rounded-md font-medium transition-colors ${
                status === s ? "bg-white text-pti-dark shadow-sm" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              {s === "all" ? "Todos" : s === "active" ? "Activas" : s === "paused" ? "Pausadas" : "Finalizadas"}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Cargando campañas…" className="mt-16" />
      ) : (
        <CampaignTable
          campaigns={data.items}
          total={data.total}
          page={data.page}
          pages={data.pages}
          sort={sort}
          onSort={handleSort}
          onPage={setPage}
          clientId={clientId}
        />
      )}
    </div>
  );
}
