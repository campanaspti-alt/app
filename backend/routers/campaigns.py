from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc
from datetime import date, timedelta
from typing import Optional

from database import get_db
from models import Campaign, CampaignMetric, AdAccount, User
from schemas import CampaignOut, CampaignListResponse
from dependencies import get_current_user, check_client_access
from services.report_generator import generate_csv

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.get("/{client_id}", response_model=CampaignListResponse)
async def list_campaigns(
    client_id: str,
    start: date = Query(default=None),
    end: date = Query(default=None),
    platform: str = Query(default="all"),
    status: str = Query(default="all"),
    objective: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    sort: str = Query(default="spend"),
    order: str = Query(default="desc"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)

    if not end:
        end = date.today()
    if not start:
        start = end - timedelta(days=29)

    sort_map = {
        "spend": func.sum(CampaignMetric.spend),
        "roas": func.avg(CampaignMetric.roas),
        "conversions": func.sum(CampaignMetric.conversions),
        "ctr": func.avg(CampaignMetric.ctr),
        "cpc": func.avg(CampaignMetric.cpc),
        "impressions": func.sum(CampaignMetric.impressions),
        "clicks": func.sum(CampaignMetric.clicks),
    }
    sort_col = sort_map.get(sort, func.sum(CampaignMetric.spend))

    base_query = (
        select(
            Campaign.id,
            Campaign.name,
            Campaign.status,
            Campaign.objective,
            Campaign.budget_daily,
            Campaign.budget_total,
            Campaign.start_date,
            Campaign.end_date,
            Campaign.synced_at,
            Campaign.platform_campaign_id,
            Campaign.ad_account_id,
            AdAccount.platform,
            func.sum(CampaignMetric.spend).label("spend"),
            func.avg(CampaignMetric.roas).label("roas"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.avg(CampaignMetric.ctr).label("ctr"),
            func.avg(CampaignMetric.cpc).label("cpc"),
            func.sum(CampaignMetric.impressions).label("impressions"),
            func.sum(CampaignMetric.clicks).label("clicks"),
        )
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .outerjoin(
            CampaignMetric,
            and_(
                CampaignMetric.campaign_id == Campaign.id,
                CampaignMetric.date >= start,
                CampaignMetric.date <= end,
            ),
        )
        .where(AdAccount.client_id == client_id)
        .group_by(
            Campaign.id, Campaign.name, Campaign.status, Campaign.objective,
            Campaign.budget_daily, Campaign.budget_total, Campaign.start_date,
            Campaign.end_date, Campaign.synced_at, Campaign.platform_campaign_id,
            Campaign.ad_account_id, AdAccount.platform,
        )
    )

    if platform and platform != "all":
        base_query = base_query.where(AdAccount.platform == platform)
    if status and status != "all":
        base_query = base_query.where(Campaign.status == status)
    if objective:
        base_query = base_query.where(Campaign.objective.ilike(f"%{objective}%"))

    # Count
    count_result = await db.execute(
        select(func.count()).select_from(base_query.subquery())
    )
    total = count_result.scalar() or 0

    # Sort and paginate
    order_fn = desc if order == "desc" else asc
    final_query = base_query.order_by(order_fn(sort_col)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(final_query)
    rows = result.fetchall()

    items = []
    for r in rows:
        items.append(CampaignOut(
            id=r.id,
            ad_account_id=r.ad_account_id,
            platform_campaign_id=r.platform_campaign_id,
            name=r.name,
            status=str(r.status).replace("CampaignStatus.", ""),
            objective=r.objective,
            budget_daily=r.budget_daily,
            budget_total=r.budget_total,
            start_date=r.start_date,
            end_date=r.end_date,
            platform=str(r.platform).replace("Platform.", ""),
            spend=round(float(r.spend or 0), 2),
            roas=round(float(r.roas or 0), 4),
            conversions=round(float(r.conversions or 0), 0),
            ctr=round(float(r.ctr or 0), 4),
            cpc=round(float(r.cpc or 0), 4),
            impressions=int(r.impressions or 0),
            clicks=int(r.clicks or 0),
            synced_at=r.synced_at,
        ))

    return CampaignListResponse(
        items=items,
        total=total,
        page=page,
        pages=max(1, -(-total // limit)),
    )


@router.get("/{client_id}/export/csv")
async def export_campaigns_csv(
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

    result = await db.execute(
        select(
            Campaign.name, AdAccount.platform, Campaign.status, Campaign.objective,
            func.sum(CampaignMetric.spend).label("spend"),
            func.avg(CampaignMetric.roas).label("roas"),
            func.sum(CampaignMetric.conversions).label("conversions"),
            func.avg(CampaignMetric.ctr).label("ctr"),
            func.avg(CampaignMetric.cpc).label("cpc"),
            func.avg(CampaignMetric.cpm).label("cpm"),
            func.sum(CampaignMetric.impressions).label("impressions"),
            func.sum(CampaignMetric.clicks).label("clicks"),
            func.sum(CampaignMetric.purchases).label("purchases"),
            func.sum(CampaignMetric.add_to_cart).label("add_to_cart"),
            func.sum(CampaignMetric.checkout_initiated).label("checkout_initiated"),
            func.sum(CampaignMetric.reach).label("reach"),
        )
        .join(AdAccount, AdAccount.id == Campaign.ad_account_id)
        .outerjoin(
            CampaignMetric,
            and_(
                CampaignMetric.campaign_id == Campaign.id,
                CampaignMetric.date >= start,
                CampaignMetric.date <= end,
            ),
        )
        .where(AdAccount.client_id == client_id)
        .group_by(Campaign.name, AdAccount.platform, Campaign.status, Campaign.objective)
    )
    rows = result.fetchall()
    campaigns_data = [
        {
            "name": r.name,
            "platform": str(r.platform).replace("Platform.", ""),
            "status": str(r.status).replace("CampaignStatus.", ""),
            "objective": r.objective,
            "spend": round(float(r.spend or 0), 2),
            "roas": round(float(r.roas or 0), 4),
            "conversions": round(float(r.conversions or 0), 0),
            "ctr": round(float(r.ctr or 0), 4),
            "cpc": round(float(r.cpc or 0), 4),
            "cpm": round(float(r.cpm or 0), 4),
            "impressions": int(r.impressions or 0),
            "clicks": int(r.clicks or 0),
            "purchases": round(float(r.purchases or 0), 0),
            "add_to_cart": round(float(r.add_to_cart or 0), 0),
            "checkout_initiated": round(float(r.checkout_initiated or 0), 0),
            "reach": int(r.reach or 0),
        }
        for r in rows
    ]

    summary = {
        "total_spend": sum(c["spend"] for c in campaigns_data),
        "roas": sum(c["roas"] for c in campaigns_data) / len(campaigns_data) if campaigns_data else 0,
        "conversions": sum(c["conversions"] for c in campaigns_data),
        "impressions": sum(c["impressions"] for c in campaigns_data),
        "clicks": sum(c["clicks"] for c in campaigns_data),
    }

    csv_bytes = generate_csv(campaigns_data, summary)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f"attachment; filename=pti_campaigns_{start}_{end}.csv"},
    )
