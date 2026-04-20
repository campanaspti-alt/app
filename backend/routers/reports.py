import secrets
import uuid
from datetime import datetime, timedelta, date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from database import get_db
from models import Report, Client, User, Campaign, AdAccount, CampaignMetric
from schemas import ReportCreate, ReportUpdate, ReportOut, ShareRequest, ScheduleRequest
from dependencies import get_current_user, require_editor_or_admin, check_client_access
from services.report_generator import generate_pdf, generate_csv

router = APIRouter(prefix="/reports", tags=["reports"])


async def _build_report_data(report: Report, db: AsyncSession) -> dict:
    config = report.config_json or {}
    dr = config.get("date_range", {})
    start = date.fromisoformat(dr.get("start", str(date.today() - timedelta(days=29))))
    end = date.fromisoformat(dr.get("end", str(date.today())))
    platforms = config.get("platforms", ["google", "meta"])

    platform_filter = None
    if "all" not in platforms:
        platform_filter = platforms

    result = await db.execute(
        select(
            Campaign.name, AdAccount.platform, Campaign.status,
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
        .where(AdAccount.client_id == report.client_id)
        .group_by(Campaign.name, AdAccount.platform, Campaign.status)
    )
    rows = result.fetchall()
    campaigns = [
        {
            "name": r.name,
            "platform": str(r.platform).replace("Platform.", ""),
            "status": str(r.status).replace("CampaignStatus.", ""),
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
        "total_spend": sum(c["spend"] for c in campaigns),
        "roas": sum(c["roas"] for c in campaigns) / len(campaigns) if campaigns else 0,
        "conversions": sum(c["conversions"] for c in campaigns),
        "ctr": sum(c["ctr"] for c in campaigns) / len(campaigns) if campaigns else 0,
        "impressions": sum(c["impressions"] for c in campaigns),
        "clicks": sum(c["clicks"] for c in campaigns),
    }
    return {"campaigns": campaigns, "summary": summary, "period": {"start": str(start), "end": str(end)}}


@router.post("", response_model=ReportOut)
async def create_report(
    body: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    await check_client_access(body.client_id, current_user, db)
    report = Report(
        id=str(uuid.uuid4()),
        client_id=body.client_id,
        created_by_user_id=current_user.id,
        name=body.name,
        config_json=body.config.dict(),
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return ReportOut.from_orm(report)


@router.get("", response_model=list[ReportOut])
async def list_reports(
    client_id: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Report).order_by(Report.created_at.desc())
    if client_id:
        await check_client_access(client_id, current_user, db)
        query = query.where(Report.client_id == client_id)
    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return [ReportOut.from_orm(r) for r in result.scalars().all()]


@router.get("/share/{token}")
async def get_shared_report(token: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Report).where(
            Report.share_token == token,
            Report.share_expires_at > datetime.utcnow(),
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado o link expirado")

    client_result = await db.execute(select(Client).where(Client.id == report.client_id))
    client = client_result.scalar_one_or_none()

    data = await _build_report_data(report, db)
    return {
        "report": ReportOut.from_orm(report),
        "client_name": client.name if client else "",
        "data": data,
    }


@router.get("/{report_id}", response_model=dict)
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    await check_client_access(report.client_id, current_user, db)
    data = await _build_report_data(report, db)
    return {"report": ReportOut.from_orm(report), "data": data}


@router.put("/{report_id}", response_model=ReportOut)
async def update_report(
    report_id: str,
    body: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    if body.name:
        report.name = body.name
    if body.config:
        report.config_json = body.config.dict()
    await db.commit()
    await db.refresh(report)
    return ReportOut.from_orm(report)


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    await db.delete(report)
    await db.commit()
    return {"message": "Reporte eliminado"}


@router.post("/{report_id}/share")
async def share_report(
    report_id: str,
    body: ShareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    report.share_token = secrets.token_urlsafe(32)
    report.share_expires_at = datetime.utcnow() + timedelta(days=body.expires_days)
    await db.commit()
    return {
        "share_token": report.share_token,
        "share_url": f"{settings_import()}/share/{report.share_token}",
        "expires_at": report.share_expires_at,
    }


def settings_import():
    from config import settings
    return settings.FRONTEND_URL


@router.post("/{report_id}/schedule")
async def schedule_report(
    report_id: str,
    body: ScheduleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    report.schedule_config = body.dict()
    await db.commit()
    return {"message": "Programación guardada", "schedule": body.dict()}


@router.get("/{report_id}/export/pdf")
async def export_pdf(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    await check_client_access(report.client_id, current_user, db)

    data = await _build_report_data(report, db)
    client_result = await db.execute(select(Client).where(Client.id == report.client_id))
    client = client_result.scalar_one_or_none()

    period = data.get("period", {})
    pdf_bytes = generate_pdf(
        client_name=client.name if client else "",
        period_start=period.get("start", ""),
        period_end=period.get("end", ""),
        consultant_name=current_user.name,
        summary=data.get("summary", {}),
        campaigns=data.get("campaigns", []),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=reporte_{report.name}.pdf"},
    )


@router.get("/{report_id}/export/csv")
async def export_csv(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    await check_client_access(report.client_id, current_user, db)

    data = await _build_report_data(report, db)
    csv_bytes = generate_csv(data.get("campaigns", []), data.get("summary", {}))
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f"attachment; filename=reporte_{report.name}.csv"},
    )
