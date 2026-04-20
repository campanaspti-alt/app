"""
Service for importing campaign data from Excel files and Google Sheets.
"""
import io
import json
import logging
import tempfile
import os
from datetime import date, datetime
from typing import Optional, List, Dict, Any

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import (
    AdAccount, Campaign, CampaignMetric, ImportFile, Platform, CampaignStatus
)
from config import settings

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"campaign_name", "date", "spend"}

SUPPORTED_METRICS = [
    "impressions", "clicks", "spend", "conversions", "revenue",
    "roas", "ctr", "cpc", "cpm", "reach", "purchases",
    "add_to_cart", "checkout_initiated", "frequency",
]


class ImportService:
    def __init__(self, client_id: str, db: AsyncSession):
        self.client_id = client_id
        self.db = db

    async def preview_excel(self, file_bytes: bytes, filename: str) -> dict:
        df = self._read_excel(file_bytes)
        preview = df.head(5).fillna("").to_dict(orient="records")
        columns = list(df.columns)
        row_count = len(df)

        # Save temp file info to DB
        import_file = ImportFile(
            client_id=self.client_id,
            source_type="excel",
            filename=filename,
            status="pending",
            rows_imported=0,
        )
        self.db.add(import_file)
        await self.db.flush()

        # Stash raw bytes temporarily in a temp file
        tmp_path = f"/tmp/pti_import_{import_file.id}.pkl"
        df.to_pickle(tmp_path)

        await self.db.commit()
        return {
            "import_id": import_file.id,
            "filename": filename,
            "detected_columns": columns,
            "row_count": row_count,
            "preview": preview,
            "status": "pending",
        }

    async def preview_sheets(self, sheet_url: str, sheet_name: Optional[str] = None) -> dict:
        df = await self._read_sheets(sheet_url, sheet_name)
        preview = df.head(5).fillna("").to_dict(orient="records")
        columns = list(df.columns)
        row_count = len(df)

        import_file = ImportFile(
            client_id=self.client_id,
            source_type="sheets",
            sheets_url=sheet_url,
            sheets_id=self._extract_sheet_id(sheet_url),
            status="pending",
            rows_imported=0,
        )
        self.db.add(import_file)
        await self.db.flush()

        tmp_path = f"/tmp/pti_import_{import_file.id}.pkl"
        df.to_pickle(tmp_path)

        await self.db.commit()
        return {
            "import_id": import_file.id,
            "filename": sheet_url,
            "detected_columns": columns,
            "row_count": row_count,
            "preview": preview,
            "status": "pending",
        }

    async def confirm_import(
        self,
        import_id: str,
        column_mapping: Dict[str, str],
        platform: str = "excel",
    ) -> dict:
        result = await self.db.execute(
            select(ImportFile).where(ImportFile.id == import_id, ImportFile.client_id == self.client_id)
        )
        import_file = result.scalar_one_or_none()
        if not import_file:
            raise ValueError("Import file not found")

        tmp_path = f"/tmp/pti_import_{import_id}.pkl"
        if not os.path.exists(tmp_path):
            raise ValueError("Import session expired. Please re-upload the file.")

        df = pd.read_pickle(tmp_path)

        # Rename columns according to mapping
        reverse_map = {v: k for k, v in column_mapping.items() if v and v in df.columns}
        df = df.rename(columns=reverse_map)

        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"Missing required columns after mapping: {missing}")

        # Ensure AdAccount
        ad_account = await self._get_or_create_ad_account(platform)
        rows_imported = 0

        for _, row in df.iterrows():
            try:
                campaign_name = str(row["campaign_name"]).strip()
                row_date = self._parse_date(row["date"])
                if not campaign_name or not row_date:
                    continue

                campaign = await self._get_or_create_campaign(ad_account.id, campaign_name, platform)
                await self._upsert_metric_from_row(campaign.id, row_date, row)
                rows_imported += 1
            except Exception as e:
                logger.warning(f"Skipping row: {e}")
                continue

        import_file.status = "processed"
        import_file.rows_imported = rows_imported
        import_file.column_mapping = column_mapping
        await self.db.commit()

        # Cleanup temp file
        try:
            os.remove(tmp_path)
        except Exception:
            pass

        return {"import_id": import_id, "rows_imported": rows_imported, "status": "processed"}

    def _read_excel(self, file_bytes: bytes) -> pd.DataFrame:
        return pd.read_excel(io.BytesIO(file_bytes))

    async def _read_sheets(self, sheet_url: str, sheet_name: Optional[str]) -> pd.DataFrame:
        sheet_id = self._extract_sheet_id(sheet_url)
        export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"

        if settings.GOOGLE_SHEETS_CREDENTIALS_JSON:
            import gspread
            from oauth2client.service_account import ServiceAccountCredentials
            creds_dict = json.loads(settings.GOOGLE_SHEETS_CREDENTIALS_JSON)
            scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
            creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
            gc = gspread.authorize(creds)
            sh = gc.open_by_key(sheet_id)
            ws = sh.worksheet(sheet_name) if sheet_name else sh.get_worksheet(0)
            data = ws.get_all_records()
            return pd.DataFrame(data)
        else:
            # Public sheet export
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.get(export_url, follow_redirects=True)
                resp.raise_for_status()
                return pd.read_excel(io.BytesIO(resp.content))

    def _extract_sheet_id(self, url: str) -> str:
        parts = url.split("/")
        try:
            d_idx = parts.index("d")
            return parts[d_idx + 1]
        except (ValueError, IndexError):
            return url

    def _parse_date(self, value) -> Optional[date]:
        if isinstance(value, date):
            return value
        if isinstance(value, datetime):
            return value.date()
        try:
            return pd.to_datetime(str(value)).date()
        except Exception:
            return None

    async def _get_or_create_ad_account(self, platform: str) -> AdAccount:
        platform_enum = Platform.excel if platform == "excel" else Platform.sheets
        result = await self.db.execute(
            select(AdAccount).where(
                AdAccount.client_id == self.client_id,
                AdAccount.platform == platform_enum,
            )
        )
        account = result.scalar_one_or_none()
        if not account:
            account = AdAccount(
                client_id=self.client_id,
                platform=platform_enum,
                account_id=f"{platform}_{self.client_id}",
                account_name=f"Importado ({platform.title()})",
                currency="USD",
                timezone="UTC",
            )
            self.db.add(account)
            await self.db.flush()
        return account

    async def _get_or_create_campaign(self, ad_account_id: str, name: str, platform: str) -> Campaign:
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.ad_account_id == ad_account_id,
                Campaign.name == name,
            )
        )
        campaign = result.scalar_one_or_none()
        if not campaign:
            campaign = Campaign(
                ad_account_id=ad_account_id,
                platform_campaign_id=f"{platform}_{name}_{self.client_id}",
                name=name,
                status=CampaignStatus.active,
                synced_at=datetime.utcnow(),
                source=platform,
            )
            self.db.add(campaign)
            await self.db.flush()
        return campaign

    async def _upsert_metric_from_row(self, campaign_id: str, metric_date: date, row: pd.Series):
        result = await self.db.execute(
            select(CampaignMetric).where(
                CampaignMetric.campaign_id == campaign_id,
                CampaignMetric.date == metric_date,
            )
        )
        metric = result.scalar_one_or_none()

        def safe_float(key: str) -> float:
            try:
                val = row.get(key, 0)
                if pd.isna(val):
                    return 0.0
                return float(val)
            except Exception:
                return 0.0

        def safe_int(key: str) -> int:
            return int(safe_float(key))

        spend = safe_float("spend")
        impressions = safe_int("impressions")
        clicks = safe_int("clicks")
        conversions = safe_float("conversions")
        revenue = safe_float("revenue")

        ctr = safe_float("ctr") or (clicks / impressions * 100 if impressions > 0 else 0)
        cpc = safe_float("cpc") or (spend / clicks if clicks > 0 else 0)
        cpm = safe_float("cpm") or (spend / impressions * 1000 if impressions > 0 else 0)
        roas = safe_float("roas") or (revenue / spend if spend > 0 else 0)
        purchases = safe_float("purchases") or conversions
        cpa = spend / conversions if conversions > 0 else 0

        if not metric:
            metric = CampaignMetric(
                campaign_id=campaign_id,
                date=metric_date,
                impressions=impressions,
                clicks=clicks,
                ctr=ctr,
                cpc=cpc,
                cpm=cpm,
                spend=spend,
                conversions=conversions,
                cpa=cpa,
                roas=roas,
                purchases=purchases,
                add_to_cart=safe_float("add_to_cart"),
                checkout_initiated=safe_float("checkout_initiated"),
                reach=safe_int("reach"),
                frequency=safe_float("frequency"),
                revenue=revenue,
            )
            self.db.add(metric)
        else:
            metric.impressions = impressions
            metric.clicks = clicks
            metric.ctr = ctr
            metric.cpc = cpc
            metric.cpm = cpm
            metric.spend = spend
            metric.conversions = conversions
            metric.cpa = cpa
            metric.roas = roas
            metric.purchases = purchases
            metric.add_to_cart = safe_float("add_to_cart")
            metric.checkout_initiated = safe_float("checkout_initiated")
            metric.reach = safe_int("reach")
            metric.frequency = safe_float("frequency")
            metric.revenue = revenue
