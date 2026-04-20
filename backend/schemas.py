from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from enum import Enum


# --- Enums ---
class UserRole(str, Enum):
    admin = "admin"
    editor = "editor"
    viewer = "viewer"


class Platform(str, Enum):
    google = "google"
    meta = "meta"
    excel = "excel"
    sheets = "sheets"
    all = "all"


class CampaignStatus(str, Enum):
    active = "active"
    paused = "paused"
    removed = "removed"
    ended = "ended"
    all = "all"


class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserOut"


class RefreshRequest(BaseModel):
    refresh_token: str


class InviteRequest(BaseModel):
    email: EmailStr
    name: str
    client_id: str
    role: UserRole = UserRole.viewer


class AcceptInviteRequest(BaseModel):
    password: str
    name: Optional[str] = None


# --- Users ---
class UserOut(BaseModel):
    id: str
    email: str
    name: str
    avatar_url: Optional[str] = None
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str
    role: UserRole = UserRole.editor


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


# --- Clients ---
class ClientCreate(BaseModel):
    name: str
    company: str
    country: str
    assigned_consultant_id: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    country: Optional[str] = None
    assigned_consultant_id: Optional[str] = None
    is_active: Optional[bool] = None


class ClientOut(BaseModel):
    id: str
    name: str
    company: str
    country: str
    assigned_consultant_id: Optional[str] = None
    assigned_consultant: Optional[UserOut] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ClientListOut(BaseModel):
    id: str
    name: str
    company: str
    country: str
    is_active: bool
    has_google: bool = False
    has_meta: bool = False
    last_sync: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Ad Accounts ---
class AdAccountOut(BaseModel):
    id: str
    client_id: str
    platform: str
    account_id: str
    account_name: str
    currency: str
    timezone: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# --- Campaigns ---
class CampaignOut(BaseModel):
    id: str
    ad_account_id: str
    platform_campaign_id: str
    name: str
    status: str
    objective: Optional[str] = None
    budget_daily: Optional[float] = None
    budget_total: Optional[float] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    platform: Optional[str] = None
    spend: Optional[float] = None
    roas: Optional[float] = None
    conversions: Optional[float] = None
    ctr: Optional[float] = None
    cpc: Optional[float] = None
    impressions: Optional[int] = None
    clicks: Optional[int] = None
    synced_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CampaignListResponse(BaseModel):
    items: List[CampaignOut]
    total: int
    page: int
    pages: int


# --- Dashboard ---
class PlatformMetrics(BaseModel):
    spend: float = 0
    roas: float = 0
    conversions: float = 0
    ctr: float = 0
    impressions: int = 0
    clicks: int = 0


class DeltaMetrics(BaseModel):
    spend_delta_pct: Optional[float] = None
    roas_delta: Optional[float] = None
    conversions_delta_pct: Optional[float] = None
    ctr_delta: Optional[float] = None


class DashboardSummary(BaseModel):
    total_spend: float = 0
    roas: float = 0
    conversions: float = 0
    ctr: float = 0
    impressions: int = 0
    clicks: int = 0
    purchases: float = 0
    add_to_cart: float = 0
    checkout_initiated: float = 0
    reach: int = 0
    vs_previous: DeltaMetrics = DeltaMetrics()
    by_platform: Dict[str, PlatformMetrics] = {}


class TimeseriesPoint(BaseModel):
    date: str
    google: Optional[float] = None
    meta: Optional[float] = None
    excel: Optional[float] = None
    total: Optional[float] = None


class AlertOut(BaseModel):
    type: str  # warning | danger | info
    message: str
    campaign_name: Optional[str] = None
    campaign_id: Optional[str] = None


# --- AI ---
class AIInsightItem(BaseModel):
    title: str
    description: str
    impact: str  # high | medium | low


class AIRecommendation(BaseModel):
    action: str
    reason: str
    expected_impact: str
    priority: str  # high | medium | low


class AIAlert(BaseModel):
    type: str
    message: str
    campaign: Optional[str] = None


class AIInsightsResponse(BaseModel):
    summary: str
    top_insights: List[AIInsightItem]
    recommendations: List[AIRecommendation]
    alerts: List[AIAlert]
    generated_at: datetime
    cached: bool = False


class AIInsightsRequest(BaseModel):
    start_date: date
    end_date: date
    campaign_ids: Optional[List[str]] = None


# --- Reports ---
class ReportConfig(BaseModel):
    metrics: List[str] = ["spend", "roas", "conversions", "ctr", "impressions"]
    date_range: Dict[str, str] = {}
    platforms: List[str] = ["google", "meta"]
    chart_types: Dict[str, str] = {}


class ReportCreate(BaseModel):
    client_id: str
    name: str
    config: ReportConfig


class ReportUpdate(BaseModel):
    name: Optional[str] = None
    config: Optional[ReportConfig] = None


class ReportOut(BaseModel):
    id: str
    client_id: str
    name: str
    config_json: Dict
    share_token: Optional[str] = None
    share_expires_at: Optional[datetime] = None
    created_at: datetime
    last_run_at: Optional[datetime] = None
    created_by: Optional[UserOut] = None

    class Config:
        from_attributes = True


class ShareRequest(BaseModel):
    expires_days: int = 30


class ScheduleRequest(BaseModel):
    frequency: str  # daily | weekly | monthly
    emails: List[EmailStr]
    day_of_week: Optional[int] = None  # 0=Mon
    day_of_month: Optional[int] = None


# --- Sync ---
class SyncLogOut(BaseModel):
    id: str
    client_id: str
    platform: str
    status: str
    records_synced: int
    error_msg: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SyncJobResponse(BaseModel):
    job_id: str
    status: str
    message: str


# --- Import (Excel / Sheets) ---
class ColumnMappingRequest(BaseModel):
    campaign_name: str
    date: str
    platform: Optional[str] = None
    impressions: Optional[str] = None
    clicks: Optional[str] = None
    spend: Optional[str] = None
    conversions: Optional[str] = None
    revenue: Optional[str] = None
    roas: Optional[str] = None
    ctr: Optional[str] = None
    cpc: Optional[str] = None
    cpm: Optional[str] = None
    reach: Optional[str] = None
    purchases: Optional[str] = None
    add_to_cart: Optional[str] = None
    checkout_initiated: Optional[str] = None


class ExcelImportResponse(BaseModel):
    import_id: str
    filename: str
    detected_columns: List[str]
    row_count: int
    preview: List[Dict[str, Any]]
    status: str


class SheetsImportRequest(BaseModel):
    sheet_url: str
    sheet_name: Optional[str] = None


class ImportConfirmRequest(BaseModel):
    import_id: str
    column_mapping: ColumnMappingRequest
    platform: str = "excel"


class ImportFileOut(BaseModel):
    id: str
    client_id: str
    source_type: str
    filename: Optional[str] = None
    sheets_url: Optional[str] = None
    status: str
    rows_imported: int
    error_msg: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Admin ---
class SystemHealth(BaseModel):
    status: str
    database: str
    redis: str
    celery: str
    total_clients: int
    total_users: int


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    pages: int
    limit: int
