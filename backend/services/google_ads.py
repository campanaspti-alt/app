import asyncio
import logging
from datetime import date, timedelta, datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
import yaml

from models import OAuthToken, AdAccount, Campaign, CampaignMetric, SyncLog, SyncStatus, Platform, CampaignStatus
from config import settings

logger = logging.getLogger(__name__)


class GoogleAdsService:
    def __init__(self, client_id: str, db: AsyncSession):
        self.client_id = client_id
        self.db = db
        self._client = None

    async def get_token(self) -> Optional[OAuthToken]:
        result = await self.db.execute(
            select(OAuthToken).where(
                OAuthToken.client_id == self.client_id,
                OAuthToken.platform == Platform.google,
            )
        )
        return result.scalar_one_or_none()

    def build_client(self, token: OAuthToken) -> GoogleAdsClient:
        config = {
            "developer_token": settings.GOOGLE_DEVELOPER_TOKEN,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "refresh_token": token.refresh_token,
            "login_customer_id": settings.GOOGLE_MCC_ID or token.account_id,
            "use_proto_plus": True,
        }
        return GoogleAdsClient.load_from_dict(config)

    async def sync(self) -> dict:
        token = await self.get_token()
        if not token:
            raise ValueError("No Google Ads token for this client")

        client = self.build_client(token)
        ga_service = client.get_service("GoogleAdsService")

        end_date = date.today()
        start_date = end_date - timedelta(days=90)

        query = f"""
            SELECT
                campaign.id,
                campaign.name,
                campaign.status,
                campaign.advertising_channel_type,
                campaign.campaign_budget,
                campaign.start_date,
                campaign.end_date,
                metrics.impressions,
                metrics.clicks,
                metrics.ctr,
                metrics.average_cpc,
                metrics.average_cpm,
                metrics.cost_micros,
                metrics.conversions,
                metrics.conversion_value,
                metrics.cost_per_conversion,
                metrics.value_per_conversion,
                segments.date
            FROM campaign
            WHERE segments.date BETWEEN '{start_date}' AND '{end_date}'
              AND metrics.impressions > 0
        """

        customer_id = token.account_id.replace("-", "")
        records_synced = 0

        for attempt in range(3):
            try:
                stream = ga_service.search_stream(customer_id=customer_id, query=query)

                # Ensure AdAccount exists
                ad_account = await self._get_or_create_ad_account(token.account_id, token.account_name or "Google Ads")

                for batch in stream:
                    for row in batch.results:
                        campaign = await self._upsert_campaign(
                            ad_account.id,
                            row.campaign,
                        )
                        await self._upsert_metric(campaign.id, row.segments.date, row.metrics)
                        records_synced += 1

                await self.db.commit()
                return {"status": "success", "records_synced": records_synced}

            except GoogleAdsException as ex:
                if attempt < 2:
                    await asyncio.sleep(2 ** (attempt + 1))
                    continue
                raise RuntimeError(f"Google Ads API error: {ex}")

        return {"status": "failed", "records_synced": 0}

    async def _get_or_create_ad_account(self, account_id: str, account_name: str) -> AdAccount:
        result = await self.db.execute(
            select(AdAccount).where(
                AdAccount.client_id == self.client_id,
                AdAccount.account_id == account_id,
                AdAccount.platform == Platform.google,
            )
        )
        account = result.scalar_one_or_none()
        if not account:
            account = AdAccount(
                client_id=self.client_id,
                platform=Platform.google,
                account_id=account_id,
                account_name=account_name,
                currency="USD",
                timezone="UTC",
            )
            self.db.add(account)
            await self.db.flush()
        return account

    async def _upsert_campaign(self, ad_account_id: str, campaign_data) -> Campaign:
        platform_id = str(campaign_data.id)
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.ad_account_id == ad_account_id,
                Campaign.platform_campaign_id == platform_id,
            )
        )
        campaign = result.scalar_one_or_none()

        status_map = {
            "ENABLED": CampaignStatus.active,
            "PAUSED": CampaignStatus.paused,
            "REMOVED": CampaignStatus.removed,
        }
        status = status_map.get(campaign_data.status.name, CampaignStatus.paused)

        if not campaign:
            campaign = Campaign(
                ad_account_id=ad_account_id,
                platform_campaign_id=platform_id,
                name=campaign_data.name,
                status=status,
                objective=campaign_data.advertising_channel_type.name,
                synced_at=datetime.utcnow(),
                source="api",
            )
            self.db.add(campaign)
            await self.db.flush()
        else:
            campaign.name = campaign_data.name
            campaign.status = status
            campaign.synced_at = datetime.utcnow()
        return campaign

    async def _upsert_metric(self, campaign_id: str, segment_date, metrics) -> CampaignMetric:
        metric_date = date.fromisoformat(segment_date)
        result = await self.db.execute(
            select(CampaignMetric).where(
                CampaignMetric.campaign_id == campaign_id,
                CampaignMetric.date == metric_date,
            )
        )
        metric = result.scalar_one_or_none()

        spend = metrics.cost_micros / 1_000_000
        clicks = metrics.clicks
        impressions = metrics.impressions
        ctr = metrics.ctr * 100
        cpc = metrics.average_cpc / 1_000_000 if metrics.average_cpc else 0
        cpm = metrics.average_cpm / 1_000_000 if metrics.average_cpm else 0
        conversions = metrics.conversions
        cpa = metrics.cost_per_conversion / 1_000_000 if conversions > 0 else 0
        roas = metrics.value_per_conversion if conversions > 0 else 0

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
                purchases=conversions,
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
            metric.purchases = conversions
        return metric

    @staticmethod
    def get_auth_url(client_id_param: str) -> str:
        from google_auth_oauthlib.flow import Flow
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                }
            },
            scopes=["https://www.googleapis.com/auth/adwords"],
            redirect_uri=settings.GOOGLE_REDIRECT_URI,
        )
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            state=client_id_param,
            include_granted_scopes="true",
        )
        return auth_url

    @staticmethod
    async def handle_callback(code: str, client_id_param: str, db: AsyncSession):
        from google_auth_oauthlib.flow import Flow
        from datetime import datetime, timedelta

        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
                }
            },
            scopes=["https://www.googleapis.com/auth/adwords"],
            redirect_uri=settings.GOOGLE_REDIRECT_URI,
        )
        flow.fetch_token(code=code)
        credentials = flow.credentials

        result = await db.execute(
            select(OAuthToken).where(
                OAuthToken.client_id == client_id_param,
                OAuthToken.platform == Platform.google,
            )
        )
        token = result.scalar_one_or_none()

        expires_at = datetime.utcnow() + timedelta(seconds=3600)
        if not token:
            token = OAuthToken(
                client_id=client_id_param,
                platform=Platform.google,
                access_token=credentials.token,
                refresh_token=credentials.refresh_token,
                expires_at=expires_at,
            )
            db.add(token)
        else:
            token.access_token = credentials.token
            token.refresh_token = credentials.refresh_token or token.refresh_token
            token.expires_at = expires_at
        await db.commit()
