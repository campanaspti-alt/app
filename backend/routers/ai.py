from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import date, timedelta

from database import get_db
from models import Client, Campaign, AdAccount, CampaignMetric, User
from schemas import AIInsightsRequest, AIInsightsResponse
from dependencies import get_current_user, check_client_access
from services.claude_ai import ClaudeAIService
from datetime import datetime

router = APIRouter(prefix="/ai", tags=["ai"])
ai_service = ClaudeAIService()


async def _get_period_metrics(db, client_id, start, end):
    result = await db.execute(
        select(
            func.sum(CampaignMetric.spend).label("spend"),
            func.sum(CampaignMetric.impressions).label("impressions"),
            func.sum(CampaignMetric.clicks).label("clicks"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.sum(CampaignMetric.purchases).label("purchases"),
            func.sum(CampaignMetric.revenue).label("revenue"),
            func.avg(CampaignMetric.roas).label("roas"),
            func.avg(CampaignMetric.ctr).label("ctr"),
            func.avg(CampaignMetric.cpc).label("cpc"),
        )
        .join(Campaign, Campaign.id == CampaignMetric.campaign_id)
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .where(
            AdAccount.client_id == client_id,
            CampaignMetric.date >= start,
            CampaignMetric.date <= end,
        )
    )
    row = result.fetchone()
    if not row:
        return {}
    spend = float(row.spend or 0)
    impressions = int(row.impressions or 0)
    clicks = int(row.clicks or 0)
    return {
        "spend": round(spend, 2),
        "impressions": impressions,
        "clicks": clicks,
        "conversions": round(float(row.conversions or 0), 2),
        "purchases": round(float(row.purchases or 0), 2),
        "revenue": round(float(row.revenue or 0), 2),
        "roas": round(float(row.roas or 0), 4),
        "ctr": round(float(row.ctr or 0), 4),
        "cpc": round(float(row.cpc or 0), 4),
        "cpa": round(spend / float(row.conversions) if row.conversions and float(row.conversions) > 0 else 0, 2),
    }


async def _get_top_campaigns(db, client_id, start, end, limit=10):
    result = await db.execute(
        select(
            Campaign.name,
            AdAccount.platform,
            Campaign.status,
            Campaign.objective,
            func.sum(CampaignMetric.spend).label("spend"),
            func.avg(CampaignMetric.roas).label("roas"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.avg(CampaignMetric.ctr).label("ctr"),
        )
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .join(CampaignMetric, CampaignMetric.campaign_id == Campaign.id)
        .where(
            AdAccount.client_id == client_id,
            CampaignMetric.date >= start,
            CampaignMetric.date <= end,
        )
        .group_by(Campaign.name, AdAccount.platform, Campaign.status, Campaign.objective)
        .having(func.sum(CampaignMetric.spend) > 0)
        .order_by(func.sum(CampaignMetric.spend).desc())
        .limit(limit)
    )
    return [
        {
            "name": r.name,
            "platform": str(r.platform).replace("Platform.", ""),
            "status": str(r.status).replace("CampaignStatus.", ""),
            "objective": r.objective,
            "spend": round(float(r.spend or 0), 2),
            "roas": round(float(r.roas or 0), 4),
            "conversions": round(float(r.conversions or 0), 2),
            "ctr": round(float(r.ctr or 0), 4),
        }
        for r in result.fetchall()
    ]


@router.post("/{client_id}/insights")
async def get_insights(
    client_id: str,
    body: AIInsightsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = await check_client_access(client_id, current_user, db)

    start = body.start_date
    end = body.end_date
    period_days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=period_days - 1)

    metrics = await _get_period_metrics(db, client_id, start, end)
    prev_metrics = await _get_period_metrics(db, client_id, prev_start, prev_end)
    top_campaigns = await _get_top_campaigns(db, client_id, start, end)

    if not metrics.get("spend") and not metrics.get("impressions"):
        raise HTTPException(status_code=422, detail="No hay datos para el período seleccionado")

    cache_key = f"insights:{client_id}:{start}:{end}"

    client_result = await db.execute(select(Client).where(Client.id == client_id))
    client_obj = client_result.scalar_one_or_none()
    client_name = client_obj.name if client_obj else client_id
    country = client_obj.country if client_obj else ""

    result = await ai_service.get_insights(
        client_name=client_name,
        country=country,
        start_date=str(start),
        end_date=str(end),
        metrics=metrics,
        previous_metrics=prev_metrics,
        top_campaigns=top_campaigns,
        cache_key=cache_key,
    )

    from datetime import datetime
    result["generated_at"] = result.get("generated_at", datetime.utcnow().isoformat())
    return result


@router.post("/{client_id}/campaign/{campaign_id}/analysis")
async def get_campaign_analysis(
    client_id: str,
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)

    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaña no encontrada")

    end = date.today()
    start = end - timedelta(days=29)

    # Metrics evolution
    evolution_result = await db.execute(
        select(
            CampaignMetric.date,
            CampaignMetric.spend,
            CampaignMetric.roas,
            CampaignMetric.conversions,
            CampaignMetric.ctr,
            CampaignMetric.cpc,
        )
        .where(
            CampaignMetric.campaign_id == campaign_id,
            CampaignMetric.date >= start,
            CampaignMetric.date <= end,
        )
        .order_by(CampaignMetric.date)
    )
    evolution = [
        {
            "date": str(r.date),
            "spend": round(float(r.spend or 0), 2),
            "roas": round(float(r.roas or 0), 4),
            "conversions": round(float(r.conversions or 0), 2),
            "ctr": round(float(r.ctr or 0), 4),
            "cpc": round(float(r.cpc or 0), 4),
        }
        for r in evolution_result.fetchall()
    ]

    # Comparison vs account average
    client_result = await db.execute(select(Client).where(Client.id == client_id))
    client_obj = client_result.scalar_one_or_none()

    comparison = await _get_top_campaigns(db, client_id, start, end, limit=20)

    cache_key = f"campaign_analysis:{campaign_id}:{start}:{end}"
    result = await ai_service.get_campaign_analysis(
        client_name=client_obj.name if client_obj else client_id,
        campaign_name=campaign.name,
        metrics_evolution=evolution,
        comparison=comparison,
        cache_key=cache_key,
    )
    return result
