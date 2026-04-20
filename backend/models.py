from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum, BigInteger, Date
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid
from database import Base


def generate_uuid():
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    admin = "admin"
    editor = "editor"
    viewer = "viewer"


class Platform(str, enum.Enum):
    google = "google"
    meta = "meta"
    excel = "excel"
    sheets = "sheets"


class SyncStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    success = "success"
    failed = "failed"


class CampaignStatus(str, enum.Enum):
    active = "active"
    paused = "paused"
    removed = "removed"
    ended = "ended"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    avatar_url = Column(String, nullable=True)
    hashed_password = Column(String, nullable=True)
    role = Column(Enum(UserRole), default=UserRole.viewer, nullable=False)
    is_active = Column(Boolean, default=True)
    invite_token = Column(String, nullable=True, unique=True)
    invite_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    assigned_clients = relationship("Client", back_populates="assigned_consultant")
    client_memberships = relationship("ClientUser", back_populates="user")
    created_reports = relationship("Report", back_populates="created_by")
    refresh_tokens = relationship("RefreshToken", back_populates="user")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="refresh_tokens")


class Client(Base):
    __tablename__ = "clients"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    company = Column(String, nullable=False)
    country = Column(String, nullable=False)
    assigned_consultant_id = Column(String, ForeignKey("users.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    assigned_consultant = relationship("User", back_populates="assigned_clients")
    members = relationship("ClientUser", back_populates="client")
    oauth_tokens = relationship("OAuthToken", back_populates="client")
    ad_accounts = relationship("AdAccount", back_populates="client")
    reports = relationship("Report", back_populates="client")
    sync_logs = relationship("SyncLog", back_populates="client")
    import_files = relationship("ImportFile", back_populates="client")


class ClientUser(Base):
    __tablename__ = "client_users"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="members")
    user = relationship("User", back_populates="client_memberships")


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    account_id = Column(String, nullable=True)
    account_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    client = relationship("Client", back_populates="oauth_tokens")


class AdAccount(Base):
    __tablename__ = "ad_accounts"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    account_id = Column(String, nullable=False)
    account_name = Column(String, nullable=False)
    currency = Column(String, default="USD")
    timezone = Column(String, default="UTC")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="ad_accounts")
    campaigns = relationship("Campaign", back_populates="ad_account")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True, default=generate_uuid)
    ad_account_id = Column(String, ForeignKey("ad_accounts.id", ondelete="CASCADE"), nullable=False)
    platform_campaign_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    status = Column(Enum(CampaignStatus), default=CampaignStatus.active)
    objective = Column(String, nullable=True)
    budget_daily = Column(Float, nullable=True)
    budget_total = Column(Float, nullable=True)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)
    source = Column(String, default="api")  # api | excel | sheets
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    ad_account = relationship("AdAccount", back_populates="campaigns")
    metrics = relationship("CampaignMetric", back_populates="campaign", cascade="all, delete-orphan")


class CampaignMetric(Base):
    __tablename__ = "campaign_metrics"

    id = Column(String, primary_key=True, default=generate_uuid)
    campaign_id = Column(String, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    impressions = Column(BigInteger, default=0)
    clicks = Column(BigInteger, default=0)
    ctr = Column(Float, default=0.0)
    cpc = Column(Float, default=0.0)
    cpm = Column(Float, default=0.0)
    spend = Column(Float, default=0.0)
    conversions = Column(Float, default=0.0)
    cpa = Column(Float, default=0.0)
    roas = Column(Float, default=0.0)
    purchases = Column(Float, default=0.0)
    add_to_cart = Column(Float, default=0.0)
    checkout_initiated = Column(Float, default=0.0)
    reach = Column(BigInteger, default=0)
    frequency = Column(Float, default=0.0)
    revenue = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    campaign = relationship("Campaign", back_populates="metrics")


class Report(Base):
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    created_by_user_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    config_json = Column(JSON, default={})
    share_token = Column(String, nullable=True, unique=True)
    share_expires_at = Column(DateTime(timezone=True), nullable=True)
    schedule_config = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_run_at = Column(DateTime(timezone=True), nullable=True)

    client = relationship("Client", back_populates="reports")
    created_by = relationship("User", back_populates="created_reports")


class SyncLog(Base):
    __tablename__ = "sync_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    platform = Column(String, nullable=False)
    status = Column(Enum(SyncStatus), default=SyncStatus.pending)
    records_synced = Column(Integer, default=0)
    error_msg = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    client = relationship("Client", back_populates="sync_logs")


class ImportFile(Base):
    __tablename__ = "import_files"

    id = Column(String, primary_key=True, default=generate_uuid)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    source_type = Column(String, nullable=False)  # excel | sheets
    filename = Column(String, nullable=True)
    sheets_url = Column(String, nullable=True)
    sheets_id = Column(String, nullable=True)
    status = Column(String, default="pending")  # pending | processed | failed
    rows_imported = Column(Integer, default=0)
    error_msg = Column(Text, nullable=True)
    column_mapping = Column(JSON, nullable=True)
    uploaded_by_user_id = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="import_files")
