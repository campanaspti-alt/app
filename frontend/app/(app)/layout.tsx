"use client";
import { useState, useEffect } from "react";
import { useRouter, useParams, usePathname } from "next/navigation";
import Sidebar from "@/components/layout/Sidebar";
import Topbar from "@/components/layout/Topbar";
import { isAuthenticated } from "@/lib/auth";
import { clientsApi, dashboardApi } from "@/lib/api";
import { getDateRange, dateToParam } from "@/lib/utils";
import type { DateRange, Client, Alert } from "@/types";

// Shared context via localStorage-based state lifting
export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [client, setClient] = useState<Client | null>(null);
  const [dateRange, setDateRange] = useState<DateRange>(getDateRange("30d"));
  const [startParam, setStartParam] = useState(dateToParam(getDateRange("30d").start));
  const [endParam, setEndParam] = useState(dateToParam(getDateRange("30d").end));
  const [platform, setPlatform] = useState("all");
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [syncing, setSyncing] = useState(false);
  const [lastSync, setLastSync] = useState<string | undefined>();

  // Extract clientId from path
  const match = pathname.match(/\/clients\/([^/]+)/);
  const clientId = match?.[1];

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
    }
  }, [router]);

  useEffect(() => {
    if (!clientId) {
      setClient(null);
      setAlerts([]);
      return;
    }
    clientsApi.get(clientId).then(setClient).catch(() => {});
    dashboardApi.alerts(clientId).then(setAlerts).catch(() => {});
    clientsApi.syncStatus(clientId).then((logs) => {
      const last = logs.find((l) => l.status === "success");
      if (last) setLastSync(last.created_at);
    }).catch(() => {});
  }, [clientId]);

  const handleDateChange = (range: DateRange, start: string, end: string) => {
    setDateRange(range);
    setStartParam(start);
    setEndParam(end);
  };

  const handleSync = async () => {
    if (!clientId) return;
    setSyncing(true);
    try {
      await clientsApi.triggerSync(clientId);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed(!sidebarCollapsed)} />

      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <Topbar
          clientName={client?.name}
          clientCountry={client?.country}
          dateRange={dateRange}
          platform={platform}
          alertCount={alerts.length}
          syncing={syncing}
          onDateChange={handleDateChange}
          onPlatformChange={setPlatform}
          onSync={clientId ? handleSync : undefined}
          lastSync={lastSync}
        />

        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
