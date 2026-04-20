import asyncio
import logging
from datetime import date, timedelta, datetime
from typing import Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import OAuthToken, AdAccount, Campaign, CampaignMetric, Platform, CampaignStatus
from config import settings

logger = logging.getLogger(__name__)

META_GRAPH_URL = "https://graph.facebook.com/v18.0"


class MetaAdsService:
    def __init__(self, client_id: str, db: AsyncSession):
        self.client_id = client_id
        self.db = db

    def _get_access_token_sync(self) -> str:
        """Prioriza el System Token global sobre tokens OAuth por cliente."""
        if settings.META_SYSTEM_TOKEN:
            return settings.META_SYSTEM_TOKEN
        return ""

    async def _get_access_token(self) -> str:
        """Prioriza system token; si no existe, busca token OAuth del cliente."""
        if settings.META_SYSTEM_TOKEN:
            return settings.META_SYSTEM_TOKEN
        result = await self.db.execute(
            select(OAuthToken).where(
                OAuthToken.client_id == self.client_id,
                OAuthToken.platform == Platform.meta,
            )
        )
        token = result.scalar_one_or_none()
        if not token:
            raise ValueError("No hay token de Meta Ads configurado para este cliente")
        return token.access_token

    async def _api_get(self, path: str, params: dict, access_token: str) -> dict:
        params["access_token"] = access_token
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    resp = await client.get(f"{META_GRAPH_URL}/{path}", params=params)
                    if resp.status_code == 429:
                        await asyncio.sleep(2 ** (attempt + 1))
                        continue
                    resp.raise_for_status()
                    return resp.json()
            except httpx.HTTPStatusError as e:
                if attempt < 2:
                    await asyncio.sleep(2 ** (attempt + 1))
                    continue
                raise RuntimeError(f"Meta API error: {e.response.text}")
        return {}

    async def sync(self) -> dict:
        """Sincroniza campañas y métricas desde Meta para este cliente.

        Usa el System Token global si está configurado, de lo contrario el token OAuth del cliente.
        Con system token, filtra sólo las cuentas de ads asignadas a este cliente en la DB.
        """
        access_token = await self._get_access_token()

        end_date = date.today()
        start_date = end_date - timedelta(days=90)

        # Si hay system token, buscar cuentas ya vinculadas al cliente en DB
        # Si no hay ninguna vinculada, listar todas las disponibles
        existing_accounts_result = await self.db.execute(
            select(AdAccount).where(
                AdAccount.client_id == self.client_id,
                AdAccount.platform == Platform.meta,
                AdAccount.is_active == True,
            )
        )
        existing_accounts = existing_accounts_result.scalars().all()

        records_synced = 0

        if existing_accounts:
            # Sincronizar sólo las cuentas ya registradas
            for account in existing_accounts:
                synced = await self._sync_account(account.account_id, access_token, start_date, end_date)
                records_synced += synced
        else:
            # Descubrir cuentas disponibles y registrarlas
            me_data = await self._api_get(
                "me/adaccounts",
                {"fields": "id,name,currency,timezone_name,account_status"},
                access_token,
            )
            for account_data in me_data.get("data", []):
                if account_data.get("account_status") not in (1, 2, 9):
                    continue  # Saltar cuentas desactivadas
                account_id = account_data["id"]
                await self._get_or_create_ad_account(
                    account_id,
                    account_data.get("name", account_id),
                    account_data.get("currency", "USD"),
                    account_data.get("timezone_name", "UTC"),
                )
                synced = await self._sync_account(account_id, access_token, start_date, end_date)
                records_synced += synced

        await self.db.commit()
        return {"status": "success", "records_synced": records_synced}

    async def _sync_account(self, account_id: str, access_token: str, start_date: date, end_date: date) -> int:
        records = 0
        try:
            ad_account = await self.db.execute(
                select(AdAccount).where(
                    AdAccount.client_id == self.client_id,
                    AdAccount.account_id == account_id,
                )
            )
            ad_account_obj = ad_account.scalar_one_or_none()

            campaigns_data = await self._api_get(
                f"{account_id}/campaigns",
                {"fields": "id,name,status,objective,daily_budget,lifetime_budget,start_time,stop_time", "limit": 200},
                access_token,
            )

            for camp_data in campaigns_data.get("data", []):
                if not ad_account_obj:
                    continue
                campaign = await self._upsert_campaign(ad_account_obj.id, camp_data)

                insights_params = {
                    "level": "campaign",
                    "time_increment": 1,
                    "time_range": '{"since":"' + str(start_date) + '","until":"' + str(end_date) + '"}',
                    "fields": (
                        "date_start,spend,impressions,clicks,ctr,cpc,cpm,"
                        "reach,frequency,actions,action_values,purchase_roas"
                    ),
                    "limit": 200,
                }

                insights = await self._api_get(
                    f"{camp_data['id']}/insights",
                    insights_params,
                    access_token,
                )

                for insight in insights.get("data", []):
                    await self._upsert_metric(campaign.id, insight)
                    records += 1
        except Exception as e:
            logger.error(f"Error syncing Meta account {account_id}: {e}")
        return records

    async def _get_or_create_ad_account(
        self, account_id: str, account_name: str, currency: str, timezone: str
    ) -> AdAccount:
        result = await self.db.execute(
            select(AdAccount).where(
                AdAccount.client_id == self.client_id,
                AdAccount.account_id == account_id,
                AdAccount.platform == Platform.meta,
            )
        )
        account = result.scalar_one_or_none()
        if not account:
            account = AdAccount(
                client_id=self.client_id,
                platform=Platform.meta,
                account_id=account_id,
                account_name=account_name,
                currency=currency,
                timezone=timezone,
            )
            self.db.add(account)
            await self.db.flush()
        else:
            account.account_name = account_name
        return account

    async def _upsert_campaign(self, ad_account_id: str, camp_data: dict) -> Campaign:
        platform_id = camp_data["id"]
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.ad_account_id == ad_account_id,
                Campaign.platform_campaign_id == platform_id,
            )
        )
        campaign = result.scalar_one_or_none()

        status_map = {
            "ACTIVE": CampaignStatus.active,
            "PAUSED": CampaignStatus.paused,
            "DELETED": CampaignStatus.removed,
            "ARCHIVED": CampaignStatus.ended,
        }
        status = status_map.get(camp_data.get("status", "PAUSED"), CampaignStatus.paused)

        daily_budget = None
        if camp_data.get("daily_budget"):
            try:
                daily_budget = float(camp_data["daily_budget"]) / 100
            except Exception:
                pass

        if not campaign:
            campaign = Campaign(
                ad_account_id=ad_account_id,
                platform_campaign_id=platform_id,
                name=camp_data["name"],
                status=status,
                objective=camp_data.get("objective"),
                budget_daily=daily_budget,
                synced_at=datetime.utcnow(),
                source="api",
            )
            self.db.add(campaign)
            await self.db.flush()
        else:
            campaign.name = camp_data["name"]
            campaign.status = status
            campaign.budget_daily = daily_budget
            campaign.synced_at = datetime.utcnow()
        return campaign

    async def _upsert_metric(self, campaign_id: str, insight: dict) -> CampaignMetric:
        metric_date = date.fromisoformat(insight["date_start"])
        result = await self.db.execute(
            select(CampaignMetric).where(
                CampaignMetric.campaign_id == campaign_id,
                CampaignMetric.date == metric_date,
            )
        )
        metric = result.scalar_one_or_none()

        actions = {a["action_type"]: float(a["value"]) for a in insight.get("actions", [])}
        action_values = {a["action_type"]: float(a["value"]) for a in insight.get("action_values", [])}
        roas_data = insight.get("purchase_roas", [{}])
        roas = float(roas_data[0].get("value", 0)) if roas_data else 0

        purchases = actions.get("offsite_conversion.fb_pixel_purchase", 0)
        add_to_cart = actions.get("offsite_conversion.fb_pixel_add_to_cart", 0)
        checkout = actions.get("offsite_conversion.fb_pixel_initiate_checkout", 0)
        revenue = action_values.get("offsite_conversion.fb_pixel_purchase", 0)

        spend = float(insight.get("spend", 0))
        impressions = int(insight.get("impressions", 0))
        clicks = int(insight.get("clicks", 0))
        ctr = float(insight.get("ctr", 0))
        cpc = float(insight.get("cpc", 0))
        cpm = float(insight.get("cpm", 0))
        reach = int(insight.get("reach", 0))
        frequency = float(insight.get("frequency", 0))
        conversions = purchases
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
                add_to_cart=add_to_cart,
                checkout_initiated=checkout,
                reach=reach,
                frequency=frequency,
                revenue=revenue,
            )
            self.db.add(metric)
        else:
            metric.spend = spend
            metric.impressions = impressions
            metric.clicks = clicks
            metric.ctr = ctr
            metric.cpc = cpc
            metric.cpm = cpm
            metric.reach = reach
            metric.frequency = frequency
            metric.conversions = conversions
            metric.cpa = cpa
            metric.roas = roas
            metric.purchases = purchases
            metric.add_to_cart = add_to_cart
            metric.checkout_initiated = checkout
            metric.revenue = revenue
        return metric

    @staticmethod
    def get_auth_url(client_id_param: str) -> str:
        """Sólo necesario si el cliente usa OAuth propio (sin system token)."""
        scopes = "ads_read,ads_management,business_management"
        redirect_uri = settings.META_REDIRECT_URI
        return (
            f"https://www.facebook.com/v18.0/dialog/oauth"
            f"?client_id={settings.META_APP_ID}"
            f"&redirect_uri={redirect_uri}"
            f"&scope={scopes}"
            f"&state={client_id_param}"
            f"&response_type=code"
        )

    @staticmethod
    async def handle_callback(code: str, client_id_param: str, db: AsyncSession):
        redirect_uri = settings.META_REDIRECT_URI
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://graph.facebook.com/v18.0/oauth/access_token",
                params={
                    "client_id": settings.META_APP_ID,
                    "client_secret": settings.META_APP_SECRET,
                    "redirect_uri": redirect_uri,
                    "code": code,
                },
            )
            resp.raise_for_status()
            token_data = resp.json()

        # Exchange for long-lived token
        async with httpx.AsyncClient() as client:
            ll_resp = await client.get(
                "https://graph.facebook.com/v18.0/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": settings.META_APP_ID,
                    "client_secret": settings.META_APP_SECRET,
                    "fb_exchange_token": token_data["access_token"],
                },
            )
            ll_resp.raise_for_status()
            ll_data = ll_resp.json()

        expires_at = datetime.utcnow() + timedelta(days=60)
        result = await db.execute(
            select(OAuthToken).where(
                OAuthToken.client_id == client_id_param,
                OAuthToken.platform == Platform.meta,
            )
        )
        token = result.scalar_one_or_none()
        if not token:
            token = OAuthToken(
                client_id=client_id_param,
                platform=Platform.meta,
                access_token=ll_data["access_token"],
                expires_at=expires_at,
            )
            db.add(token)
        else:
            token.access_token = ll_data["access_token"]
            token.expires_at = expires_at
        await db.commit()

    @staticmethod
    async def list_accessible_accounts(access_token: str) -> list:
        """Retorna todas las cuentas de ads accesibles con el token dado."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{META_GRAPH_URL}/me/adaccounts",
                params={
                    "access_token": access_token,
                    "fields": "id,name,currency,timezone_name,account_status",
                    "limit": 200,
                },
            )
            resp.raise_for_status()
            data = resp.json()
        return [
            {
                "account_id": a["id"],
                "account_name": a.get("name", a["id"]),
                "currency": a.get("currency", "USD"),
                "timezone": a.get("timezone_name", "UTC"),
                "status": a.get("account_status"),
            }
            for a in data.get("data", [])
        ]
