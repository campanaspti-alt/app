export type UserRole = "admin" | "editor" | "viewer";
export type Platform = "google" | "meta" | "excel" | "sheets" | "all";
export type CampaignStatus = "active" | "paused" | "removed" | "ended" | "all";

export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url?: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AuthState {
  user: User | null;
  access_token: string | null;
  refresh_token: string | null;
}

export interface Client {
  id: string;
  name: string;
  company: string;
  country: string;
  assigned_consultant_id?: string;
  assigned_consultant?: User;
  is_active: boolean;
  created_at: string;
}

export interface ClientList extends Client {
  has_google: boolean;
  has_meta: boolean;
  last_sync?: string;
}

export interface AdAccount {
  id: string;
  client_id: string;
  platform: Platform;
  account_id: string;
  account_name: string;
  currency: string;
  timezone: string;
  is_active: boolean;
  created_at: string;
}

export interface Campaign {
  id: string;
  ad_account_id: string;
  platform_campaign_id: string;
  name: string;
  status: string;
  objective?: string;
  budget_daily?: number;
  budget_total?: number;
  start_date?: string;
  end_date?: string;
  platform?: string;
  spend?: number;
  roas?: number;
  conversions?: number;
  ctr?: number;
  cpc?: number;
  impressions?: number;
  clicks?: number;
  synced_at?: string;
}

export interface CampaignListResponse {
  items: Campaign[];
  total: number;
  page: number;
  pages: number;
}

export interface PlatformMetrics {
  spend: number;
  roas: number;
  conversions: number;
  ctr: number;
  impressions: number;
  clicks: number;
}

export interface DeltaMetrics {
  spend_delta_pct?: number;
  roas_delta?: number;
  conversions_delta_pct?: number;
  ctr_delta?: number;
}

export interface DashboardSummary {
  total_spend: number;
  roas: number;
  conversions: number;
  ctr: number;
  impressions: number;
  clicks: number;
  purchases: number;
  add_to_cart: number;
  checkout_initiated: number;
  reach: number;
  vs_previous: DeltaMetrics;
  by_platform: Record<string, PlatformMetrics>;
}

export interface TimeseriesPoint {
  date: string;
  google?: number;
  meta?: number;
  excel?: number;
  total?: number;
}

export interface Alert {
  type: "warning" | "danger" | "info";
  message: string;
  campaign_name?: string;
  campaign_id?: string;
}

export interface AIInsight {
  title: string;
  description: string;
  impact: "high" | "medium" | "low";
}

export interface AIRecommendation {
  action: string;
  reason: string;
  expected_impact: string;
  priority: "high" | "medium" | "low";
}

export interface AIAlert {
  type: "warning" | "info" | "danger";
  message: string;
  campaign?: string;
}

export interface AIInsightsResponse {
  summary: string;
  top_insights: AIInsight[];
  recommendations: AIRecommendation[];
  alerts: AIAlert[];
  generated_at: string;
  cached: boolean;
}

export interface Report {
  id: string;
  client_id: string;
  name: string;
  config_json: {
    metrics?: string[];
    date_range?: { start: string; end: string };
    platforms?: string[];
    chart_types?: Record<string, string>;
  };
  share_token?: string;
  share_expires_at?: string;
  created_at: string;
  last_run_at?: string;
  created_by?: User;
}

export interface SyncLog {
  id: string;
  client_id: string;
  platform: string;
  status: "pending" | "running" | "success" | "failed";
  records_synced: number;
  error_msg?: string;
  created_at: string;
  completed_at?: string;
}

export interface ImportFile {
  id: string;
  client_id: string;
  source_type: "excel" | "sheets";
  filename?: string;
  sheets_url?: string;
  status: "pending" | "processed" | "failed";
  rows_imported: number;
  error_msg?: string;
  created_at: string;
}

export interface ExcelPreview {
  import_id: string;
  filename: string;
  detected_columns: string[];
  row_count: number;
  preview: Record<string, unknown>[];
  status: string;
}

export interface ColumnMapping {
  campaign_name: string;
  date: string;
  platform?: string;
  impressions?: string;
  clicks?: string;
  spend?: string;
  conversions?: string;
  revenue?: string;
  roas?: string;
  ctr?: string;
  cpc?: string;
  cpm?: string;
  reach?: string;
  purchases?: string;
  add_to_cart?: string;
  checkout_initiated?: string;
}

export interface DateRange {
  start: Date;
  end: Date;
}

export type DatePreset = "today" | "yesterday" | "7d" | "30d" | "this_month" | "last_month" | "custom";

export const COUNTRY_FLAGS: Record<string, string> = {
  Argentina: "🇦🇷",
  Chile: "🇨🇱",
  Uruguay: "🇺🇾",
  Colombia: "🇨🇴",
  México: "🇲🇽",
  Mexico: "🇲🇽",
  España: "🇪🇸",
  Spain: "🇪🇸",
};

export const METRIC_LABELS: Record<string, string> = {
  spend: "Gasto",
  roas: "ROAS",
  conversions: "Conversiones",
  ctr: "CTR",
  impressions: "Impresiones",
  clicks: "Clics",
  purchases: "Compras",
  reach: "Alcance",
  cpc: "CPC",
  cpm: "CPM",
  cpa: "CPA",
};
