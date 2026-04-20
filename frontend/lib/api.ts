import axios, { type AxiosInstance, type AxiosRequestConfig } from "axios";
import { getAccessToken, getRefreshToken, saveAuth, clearAuth } from "./auth";
import type {
  User, Client, ClientList, AdAccount, Campaign, CampaignListResponse,
  DashboardSummary, TimeseriesPoint, Alert, AIInsightsResponse,
  AIInsightsRequest, Report, SyncLog, ExcelPreview, ImportFile,
  ColumnMapping,
} from "@/types";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach token
api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Auto-refresh on 401
let refreshing = false;
let queue: Array<() => void> = [];

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config as AxiosRequestConfig & { _retry?: boolean };
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      if (!refreshing) {
        refreshing = true;
        try {
          const rt = getRefreshToken();
          if (!rt) throw new Error("No refresh token");
          const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: rt });
          saveAuth(data.access_token, data.refresh_token, data.user);
          queue.forEach((fn) => fn());
          queue = [];
        } catch {
          clearAuth();
          window.location.href = "/login";
          return Promise.reject(error);
        } finally {
          refreshing = false;
        }
      }
      return new Promise((resolve) => {
        queue.push(() => resolve(api(original)));
      });
    }
    return Promise.reject(error);
  }
);

// --- Auth ---
export const authApi = {
  login: async (email: string, password: string) => {
    const { data } = await api.post("/auth/login", { email, password });
    return data as { access_token: string; refresh_token: string; user: User };
  },
  logout: async (refresh_token: string) => {
    await api.post("/auth/logout", { refresh_token });
  },
  me: async () => {
    const { data } = await api.get("/auth/me");
    return data as User;
  },
  invite: async (body: { email: string; name: string; client_id: string; role: string }) => {
    const { data } = await api.post("/auth/invite", body);
    return data;
  },
  acceptInvite: async (token: string, password: string) => {
    const { data } = await api.post(`/auth/accept-invite/${token}`, { password });
    return data;
  },
  googleConnectUrl: async (clientId: string) => {
    const { data } = await api.get(`/auth/google/connect?client_id=${clientId}`);
    return data.url as string;
  },
  metaConnectUrl: async (clientId: string) => {
    const { data } = await api.get(`/auth/meta/connect?client_id=${clientId}`);
    return data.url as string;
  },
};

// --- Clients ---
export const clientsApi = {
  list: async (search?: string, page = 1, limit = 20) => {
    const params = new URLSearchParams({ page: String(page), limit: String(limit) });
    if (search) params.set("search", search);
    const { data } = await api.get(`/clients?${params}`);
    return data as ClientList[];
  },
  get: async (id: string) => {
    const { data } = await api.get(`/clients/${id}`);
    return data as Client;
  },
  create: async (body: { name: string; company: string; country: string; assigned_consultant_id?: string }) => {
    const { data } = await api.post("/clients", body);
    return data as Client;
  },
  update: async (id: string, body: Partial<Client>) => {
    const { data } = await api.put(`/clients/${id}`, body);
    return data as Client;
  },
  delete: async (id: string) => {
    await api.delete(`/clients/${id}`);
  },
  accounts: async (id: string) => {
    const { data } = await api.get(`/clients/${id}/accounts`);
    return data as AdAccount[];
  },
  triggerSync: async (id: string) => {
    const { data } = await api.post(`/clients/${id}/sync`);
    return data;
  },
  syncStatus: async (id: string) => {
    const { data } = await api.get(`/clients/${id}/sync-status`);
    return data as SyncLog[];
  },
  importHistory: async (id: string) => {
    const { data } = await api.get(`/clients/${id}/import/history`);
    return data as ImportFile[];
  },
};

// --- Import ---
export const importApi = {
  previewExcel: async (clientId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    const { data } = await api.post(`/clients/${clientId}/import/excel/preview`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data as ExcelPreview;
  },
  previewSheets: async (clientId: string, sheet_url: string, sheet_name?: string) => {
    const { data } = await api.post(`/clients/${clientId}/import/sheets/preview`, { sheet_url, sheet_name });
    return data as ExcelPreview;
  },
  confirm: async (clientId: string, import_id: string, column_mapping: ColumnMapping, platform: string) => {
    const { data } = await api.post(`/clients/${clientId}/import/confirm`, {
      import_id,
      column_mapping,
      platform,
    });
    return data;
  },
};

// --- Dashboard ---
export const dashboardApi = {
  summary: async (clientId: string, start: string, end: string, platform = "all") => {
    const { data } = await api.get(
      `/dashboard/${clientId}/summary?start=${start}&end=${end}&platform=${platform}`
    );
    return data as DashboardSummary;
  },
  timeseries: async (clientId: string, start: string, end: string, metric = "spend", platform = "all") => {
    const { data } = await api.get(
      `/dashboard/${clientId}/timeseries?start=${start}&end=${end}&metric=${metric}&platform=${platform}`
    );
    return data as TimeseriesPoint[];
  },
  topPerformers: async (clientId: string, metric = "roas", limit = 5, start: string, end: string) => {
    const { data } = await api.get(
      `/dashboard/${clientId}/top-performers?metric=${metric}&limit=${limit}&start=${start}&end=${end}`
    );
    return data as Campaign[];
  },
  lowPerformers: async (clientId: string, metric = "roas", limit = 5, start: string, end: string) => {
    const { data } = await api.get(
      `/dashboard/${clientId}/low-performers?metric=${metric}&limit=${limit}&start=${start}&end=${end}`
    );
    return data as Campaign[];
  },
  alerts: async (clientId: string) => {
    const { data } = await api.get(`/dashboard/${clientId}/alerts`);
    return data as Alert[];
  },
};

// --- Campaigns ---
export const campaignsApi = {
  list: async (
    clientId: string,
    params: {
      start?: string; end?: string; platform?: string; status?: string;
      page?: number; limit?: number; sort?: string; order?: string;
    }
  ) => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => v !== undefined && q.set(k, String(v)));
    const { data } = await api.get(`/campaigns/${clientId}?${q}`);
    return data as CampaignListResponse;
  },
  exportCsv: (clientId: string, start: string, end: string, platform = "all") => {
    return `${BASE_URL}/campaigns/${clientId}/export/csv?start=${start}&end=${end}&platform=${platform}`;
  },
};

// --- AI ---
export const aiApi = {
  insights: async (clientId: string, body: AIInsightsRequest) => {
    const { data } = await api.post(`/ai/${clientId}/insights`, body);
    return data as AIInsightsResponse;
  },
  campaignAnalysis: async (clientId: string, campaignId: string) => {
    const { data } = await api.post(`/ai/${clientId}/campaign/${campaignId}/analysis`);
    return data;
  },
};

// --- Reports ---
export const reportsApi = {
  list: async (clientId?: string, page = 1) => {
    const q = new URLSearchParams({ page: String(page) });
    if (clientId) q.set("client_id", clientId);
    const { data } = await api.get(`/reports?${q}`);
    return data as Report[];
  },
  get: async (id: string) => {
    const { data } = await api.get(`/reports/${id}`);
    return data as { report: Report; data: unknown };
  },
  getShared: async (token: string) => {
    const { data } = await api.get(`/reports/share/${token}`);
    return data;
  },
  create: async (body: { client_id: string; name: string; config: object }) => {
    const { data } = await api.post("/reports", body);
    return data as Report;
  },
  update: async (id: string, body: { name?: string; config?: object }) => {
    const { data } = await api.put(`/reports/${id}`, body);
    return data as Report;
  },
  delete: async (id: string) => {
    await api.delete(`/reports/${id}`);
  },
  share: async (id: string, expires_days = 30) => {
    const { data } = await api.post(`/reports/${id}/share`, { expires_days });
    return data as { share_token: string; share_url: string; expires_at: string };
  },
  schedule: async (id: string, body: object) => {
    const { data } = await api.post(`/reports/${id}/schedule`, body);
    return data;
  },
  exportPdfUrl: (id: string) => `${BASE_URL}/reports/${id}/export/pdf`,
  exportCsvUrl: (id: string) => `${BASE_URL}/reports/${id}/export/csv`,
};

// --- Admin ---
export const adminApi = {
  users: async (page = 1) => {
    const { data } = await api.get(`/admin/users?page=${page}`);
    return data as User[];
  },
  createUser: async (body: { email: string; name: string; password: string; role: string }) => {
    const { data } = await api.post("/admin/users", body);
    return data as User;
  },
  updateUser: async (id: string, body: object) => {
    const { data } = await api.put(`/admin/users/${id}`, body);
    return data as User;
  },
  syncStatus: async () => {
    const { data } = await api.get("/admin/sync-status");
    return data;
  },
  health: async () => {
    const { data } = await api.get("/admin/health");
    return data;
  },
};

export default api;
