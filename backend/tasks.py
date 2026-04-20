import asyncio
import logging
from datetime import datetime, timedelta
from celery_app import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="tasks.sync_client_task", bind=True, max_retries=3)
def sync_client_task(self, client_id: str):
    return run_async(_sync_client(client_id, self.request.id))


@celery_app.task(name="tasks.sync_all_clients")
def sync_all_clients():
    return run_async(_sync_all())


@celery_app.task(name="tasks.send_scheduled_reports")
def send_scheduled_reports():
    return run_async(_send_scheduled_reports())


@celery_app.task(name="tasks.renew_meta_tokens")
def renew_meta_tokens():
    return run_async(_renew_meta_tokens())


async def _sync_client(client_id: str, job_id: str):
    from database import AsyncSessionLocal
    from models import SyncLog, SyncStatus, OAuthToken, Platform
    from sqlalchemy import select
    from services.google_ads import GoogleAdsService
    from services.meta_ads import MetaAdsService

    async with AsyncSessionLocal() as db:
        # Track consecutive failures
        consecutive_failures = await _count_consecutive_failures(db, client_id)

        for platform in [Platform.google, Platform.meta]:
            token_result = await db.execute(
                select(OAuthToken).where(
                    OAuthToken.client_id == client_id,
                    OAuthToken.platform == platform,
                )
            )
            token = token_result.scalar_one_or_none()
            if not token:
                continue

            log = SyncLog(
                client_id=client_id,
                platform=str(platform).replace("Platform.", ""),
                status=SyncStatus.running,
            )
            db.add(log)
            await db.flush()

            try:
                if platform == Platform.google:
                    service = GoogleAdsService(client_id, db)
                else:
                    service = MetaAdsService(client_id, db)

                result = await service.sync()
                log.status = SyncStatus.success
                log.records_synced = result.get("records_synced", 0)
                log.completed_at = datetime.utcnow()
                await db.commit()

            except Exception as e:
                log.status = SyncStatus.failed
                log.error_msg = str(e)[:500]
                log.completed_at = datetime.utcnow()
                await db.commit()

                logger.error(f"Sync failed for client {client_id} platform {platform}: {e}")

                # Alert admin after 2 consecutive failures
                if consecutive_failures >= 1:
                    await _alert_admins(db, client_id, str(platform), str(e))


async def _sync_all():
    from database import AsyncSessionLocal
    from models import Client
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Client).where(Client.is_active == True))
        clients = result.scalars().all()

    for client in clients:
        sync_client_task.delay(client.id)

    logger.info(f"Queued sync for {len(clients)} clients")
    return {"queued": len(clients)}


async def _count_consecutive_failures(db, client_id: str) -> int:
    from models import SyncLog, SyncStatus
    from sqlalchemy import select

    result = await db.execute(
        select(SyncLog)
        .where(SyncLog.client_id == client_id)
        .order_by(SyncLog.created_at.desc())
        .limit(2)
    )
    logs = result.scalars().all()
    return sum(1 for l in logs if l.status == SyncStatus.failed)


async def _alert_admins(db, client_id: str, platform: str, error: str):
    from models import User, UserRole, Client
    from sqlalchemy import select
    from services.email_service import send_sync_alert_email

    admins = await db.execute(select(User).where(User.role == UserRole.admin, User.is_active == True))
    admin_emails = [u.email for u in admins.scalars().all()]

    client_result = await db.execute(select(Client).where(Client.id == client_id))
    client = client_result.scalar_one_or_none()
    client_name = client.name if client else client_id

    if admin_emails:
        await send_sync_alert_email(admin_emails, client_name, platform, error)


async def _send_scheduled_reports():
    from database import AsyncSessionLocal
    from models import Report, Client, User
    from sqlalchemy import select
    from services.report_generator import generate_pdf
    from services.email_service import send_report_email
    import json

    today = datetime.utcnow()

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Report).where(Report.schedule_config.isnot(None))
        )
        reports = result.scalars().all()

        for report in reports:
            config = report.schedule_config or {}
            frequency = config.get("frequency")
            emails = config.get("emails", [])

            should_send = False
            if frequency == "daily":
                should_send = True
            elif frequency == "weekly" and today.weekday() == config.get("day_of_week", 0):
                should_send = True
            elif frequency == "monthly" and today.day == config.get("day_of_month", 1):
                should_send = True

            if should_send and emails:
                try:
                    client_result = await db.execute(select(Client).where(Client.id == report.client_id))
                    client = client_result.scalar_one_or_none()
                    await send_report_email(emails, client.name if client else "", report.name)
                except Exception as e:
                    logger.error(f"Failed to send scheduled report {report.id}: {e}")


async def _renew_meta_tokens():
    from database import AsyncSessionLocal
    from models import OAuthToken, Platform
    from sqlalchemy import select
    import httpx
    from config import settings

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(OAuthToken).where(
                OAuthToken.platform == Platform.meta,
                OAuthToken.expires_at < datetime.utcnow() + timedelta(days=10),
            )
        )
        tokens = result.scalars().all()

        for token in tokens:
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.get(
                        "https://graph.facebook.com/v18.0/oauth/access_token",
                        params={
                            "grant_type": "fb_exchange_token",
                            "client_id": settings.META_APP_ID,
                            "client_secret": settings.META_APP_SECRET,
                            "fb_exchange_token": token.access_token,
                        },
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        token.access_token = data["access_token"]
                        token.expires_at = datetime.utcnow() + timedelta(days=60)
                        await db.commit()
                        logger.info(f"Renewed Meta token for client {token.client_id}")
            except Exception as e:
                logger.error(f"Failed to renew Meta token {token.id}: {e}")
