from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import date, timedelta
from typing import Optional

from database import get_db
from models import (
    Client, AdAccount, Campaign, CampaignMetric, OAuthToken, User
)
from schemas import DashboardSummary, TimeseriesPoint, AlertOut, PlatformMetrics, DeltaMetrics
from dependencies import get_current_user, check_client_access

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _delta_pct(current: float, previous: float) -> Optional[float]:
    if previous == 0:
        return None
    return round((current - previous) / previous * 100, 2)


async def _get_metrics(
    db: AsyncSession,
    client_id: str,
    start: date,
    end: date,
    platform: Optional[str] = None,
) -> dict:
    """Aggregate metrics for a client over a date range."""
    query = (
        select(
            func.sum(CampaignMetric.spend).label("spend"),
            func.sum(CampaignMetric.impressions).label("impressions"),
            func.sum(CampaignMetric.clicks).label("clicks"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.sum(CampaignMetric.purchases).label("purchases"),
            func.sum(CampaignMetric.add_to_cart).label("add_to_cart"),
            func.sum(CampaignMetric.checkout_initiated).label("checkout_initiated"),
            func.sum(CampaignMetric.reach).label("reach"),
            func.sum(CampaignMetric.revenue).label("revenue"),
        )
        .join(Campaign, Campaign.id == CampaignMetric.campaign_id)
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .where(
            AdAccount.client_id == client_id,
            CampaignMetric.date >= start,
            CampaignMetric.date <= end,
        )
    )
    if platform and platform != "all":
        query = query.where(AdAccount.platform == platform)

    result = await db.execute(query)
    row = result.fetchone()
    if not row:
        return {}

    spend = float(row.spend or 0)
    impressions = int(row.impressions or 0)
    clicks = int(row.clicks or 0)
    conversions = float(row.conversions or 0)
    revenue = float(row.revenue or 0)

    return {
        "spend": spend,
        "impressions": impressions,
        "clicks": clicks,
        "conversions": conversions,
        "purchases": float(row.purchases or 0),
        "add_to_cart": float(row.add_to_cart or 0),
        "checkout_initiated": float(row.checkout_initiated or 0),
        "reach": int(row.reach or 0),
        "revenue": revenue,
        "ctr": round(clicks / impressions * 100, 4) if impressions > 0 else 0,
        "roas": round(revenue / spend, 4) if spend > 0 else 0,
        "cpa": round(spend / conversions, 2) if conversions > 0 else 0,
    }


@router.get("/{client_id}/summary", response_model=DashboardSummary)
async def get_summary(
    client_id: str,
    start: date = Query(default=None),
    end: date = Query(default=None),
    platform: str = Query(default="all"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)

    if not end:
        end = date.today()
    if not start:
        start = end - timedelta(days=29)

    period_days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=period_days - 1)

    current = await _get_metrics(db, client_id, start, end, platform if platform != "all" else None)
    previous = await _get_metrics(db, client_id, prev_start, prev_end, platform if platform != "all" else None)

    # By platform
    by_platform = {}
    for plt in ["google", "meta", "excel", "sheets"]:
        m = await _get_metrics(db, client_id, start, end, plt)
        if m.get("spend", 0) > 0 or m.get("impressions", 0) > 0:
            by_platform[plt] = PlatformMetrics(
                spend=m.get("spend", 0),
                roas=m.get("roas", 0),
                conversions=m.get("conversions", 0),
                ctr=m.get("ctr", 0),
                impressions=m.get("impressions", 0),
                clicks=m.get("clicks", 0),
            )

    vs_previous = DeltaMetrics(
        spend_delta_pct=_delta_pct(current.get("spend", 0), previous.get("spend", 0)),
        roas_delta=round(current.get("roas", 0) - previous.get("roas", 0), 4),
        conversions_delta_pct=_delta_pct(current.get("conversions", 0), previous.get("conversions", 0)),
        ctr_delta=round(current.get("ctr", 0) - previous.get("ctr", 0), 4),
    )

    return DashboardSummary(
        total_spend=current.get("spend", 0),
        roas=current.get("roas", 0),
        conversions=current.get("conversions", 0),
        ctr=current.get("ctr", 0),
        impressions=current.get("impressions", 0),
        clicks=current.get("clicks", 0),
        purchases=current.get("purchases", 0),
        add_to_cart=current.get("add_to_cart", 0),
        checkout_initiated=current.get("checkout_initiated", 0),
        reach=current.get("reach", 0),
        vs_previous=vs_previous,
        by_platform=by_platform,
    )


@router.get("/{client_id}/timeseries", response_model=list[TimeseriesPoint])
async def get_timeseries(
    client_id: str,
    start: date = Query(default=None),
    end: date = Query(default=None),
    metric: str = Query(default="spend"),
    platform: str = Query(default="all"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)

    if not end:
        end = date.today()
    if not start:
        start = end - timedelta(days=29)

    metric_col_map = {
        "spend": CampaignMetric.spend,
        "roas": CampaignMetric.roas,
        "conversions": CampaignMetric.conversions,
        "ctr": CampaignMetric.ctr,
        "impressions": CampaignMetric.impressions,
        "clicks": CampaignMetric.clicks,
        "purchases": CampaignMetric.purchases,
        "reach": CampaignMetric.reach,
    }
    metric_col = metric_col_map.get(metric, CampaignMetric.spend)

    results = {}
    platforms_to_query = ["google", "meta", "excel", "sheets"] if platform == "all" else [platform]

    for plt in platforms_to_query:
        query = (
            select(
                CampaignMetric.date,
                func.sum(metric_col).label("value"),
            )
            .join(Campaign, Campaign.id == CampaignMetric.campaign_id)
            .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
            .where(
                AdAccount.client_id == client_id,
                AdAccount.platform == plt,
                CampaignMetric.date >= start,
                CampaignMetric.date <= end,
            )
            .group_by(CampaignMetric.date)
            .order_by(CampaignMetric.date)
        )
        result = await db.execute(query)
        for row in result.fetchall():
            d = str(row.date)
            if d not in results:
                results[d] = {"date": d}
            results[d][plt] = round(float(row.value or 0), 4)

    # Fill dates
    current = start
    while current <= end:
        d = str(current)
        if d not in results:
            results[d] = {"date": d}
        current += timedelta(days=1)

    points = []
    for d in sorted(results.keys()):
        row = results[d]
        total = sum(v for k, v in row.items() if k != "date" and isinstance(v, (int, float)))
        points.append(TimeseriesPoint(
            date=d,
            google=row.get("google"),
            meta=row.get("meta"),
            excel=row.get("excel"),
            total=round(total, 4) if total > 0 else None,
        ))
    return points


@router.get("/{client_id}/top-performers")
async def top_performers(
    client_id: str,
    metric: str = Query(default="roas"),
    limit: int = Query(default=5),
    start: date = Query(default=None),
    end: date = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)
    return await _performers(db, client_id, metric, limit, start, end, top=True)


@router.get("/{client_id}/low-performers")
async def low_performers(
    client_id: str,
    metric: str = Query(default="roas"),
    limit: int = Query(default=5),
    start: date = Query(default=None),
    end: date = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)
    return await _performers(db, client_id, metric, limit, start, end, top=False)


async def _performers(db, client_id, metric, limit, start, end, top=True):
    if not end:
        end = date.today()
    if not start:
        start = end - timedelta(days=29)

    metric_col_map = {
        "roas": func.avg(CampaignMetric.roas),
        "spend": func.sum(CampaignMetric.spend),
        "conversions": func.sum(CampaignMetric.conversions),
        "ctr": func.avg(CampaignMetric.ctr),
        "cpa": func.avg(CampaignMetric.cpa),
    }
    agg = metric_col_map.get(metric, func.avg(CampaignMetric.roas))

    query = (
        select(
            Campaign.id,
            Campaign.name,
            AdAccount.platform,
            Campaign.status,
            func.sum(CampaignMetric.spend).label("spend"),
            func.avg(CampaignMetric.roas).label("roas"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.avg(CampaignMetric.ctr).label("ctr"),
            agg.label("sort_val"),
        )
        .join(Campaign, Campaign.id == CampaignMetric.campaign_id)
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .where(
            AdAccount.client_id == client_id,
            CampaignMetric.date >= start,
            CampaignMetric.date <= end,
        )
        .group_by(Campaign.id, Campaign.name, AdAccount.platform, Campaign.status)
        .having(func.sum(CampaignMetric.spend) > 0)
        .order_by(agg.desc() if top else agg.asc())
        .limit(limit)
    )
    result = await db.execute(query)
    return [
        {
            "id": r.id,
            "name": r.name,
            "platform": str(r.platform),
            "status": str(r.status),
            "spend": round(float(r.spend or 0), 2),
            "roas": round(float(r.roas or 0), 4),
            "conversions": round(float(r.conversions or 0), 0),
            "ctr": round(float(r.ctr or 0), 4),
        }
        for r in result.fetchall()
    ]


@router.get("/{client_id}/alerts", response_model=list[AlertOut])
async def get_alerts(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)
    alerts = []
    today = date.today()
    period_start = today - timedelta(days=29)

    # ROAS avg
    roas_result = await db.execute(
        select(func.avg(CampaignMetric.roas))
        .join(Campaign, Campaign.id == CampaignMetric.campaign_id)
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .where(AdAccount.client_id == client_id, CampaignMetric.date >= period_start, CampaignMetric.roas > 0)
    )
    avg_roas = float(roas_result.scalar() or 0)

    # Campaigns with low ROAS
    if avg_roas > 0:
        low_roas_result = await db.execute(
            select(Campaign.name, func.avg(CampaignMetric.roas).label("camp_roas"))
            .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
            .join(CampaignMetric, CampaignMetric.campaign_id == Campaign.id)
            .where(
                AdAccount.client_id == client_id,
                CampaignMetric.date >= period_start,
                Campaign.status == "active",
            )
            .group_by(Campaign.id, Campaign.name)
            .having(func.avg(CampaignMetric.roas) < avg_roas * 0.5)
        )
        for row in low_roas_result.fetchall():
            alerts.append(AlertOut(
                type="warning",
                message=f"ROAS de {row.camp_roas:.2f} es menor al 50% del promedio ({avg_roas:.2f})",
                campaign_name=row.name,
            ))

    # Campaigns with no recent metrics
    stale_result = await db.execute(
        select(Campaign.id, Campaign.name)
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .where(
            AdAccount.client_id == client_id,
            Campaign.status == "active",
            Campaign.synced_at < today - timedelta(hours=48),
        )
    )
    for row in stale_result.fetchall():
        alerts.append(AlertOut(
            type="warning",
            message="Campaña activa sin actualización de métricas en más de 48h",
            campaign_name=row.name,
            campaign_id=row.id,
        ))

    # Token expiry
    from datetime import datetime
    token_result = await db.execute(
        select(OAuthToken).where(
            OAuthToken.client_id == client_id,
            OAuthToken.expires_at.isnot(None),
        )
    )
    for token in token_result.scalars().all():
        if token.expires_at:
            days_left = (token.expires_at.replace(tzinfo=None) - datetime.utcnow()).days
            if days_left < 7:
                platform_name = str(token.platform).replace("Platform.", "").title()
                alerts.append(AlertOut(
                    type="danger" if days_left < 3 else "warning",
                    message=f"Token de {platform_name} Ads expira en {days_left} días",
                ))

    return alerts
