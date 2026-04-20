"""
Seed script: creates 2 demo clients with campaigns and 90 days of metrics.
Run: python scripts/seed.py
"""
import asyncio
import uuid
import random
from datetime import date, timedelta
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed():
    import sys
    sys.path.insert(0, ".")
    from database import AsyncSessionLocal, init_db
    from models import (
        User, UserRole, Client, AdAccount, Campaign, CampaignMetric,
        Platform, CampaignStatus
    )

    await init_db()

    async with AsyncSessionLocal() as db:
        # Admin user
        admin = User(
            id=str(uuid.uuid4()),
            email="admin@pticonsultingpartner.com",
            name="Admin PTI",
            role=UserRole.admin,
            hashed_password=pwd_context.hash("Admin1234!"),
            is_active=True,
        )
        db.add(admin)

        # Editor consultant
        editor = User(
            id=str(uuid.uuid4()),
            email="consultor@pticonsultingpartner.com",
            name="María González",
            role=UserRole.editor,
            hashed_password=pwd_context.hash("Editor1234!"),
            is_active=True,
        )
        db.add(editor)

        await db.flush()

        clients_data = [
            {"name": "TiendaMax", "company": "TiendaMax S.A.", "country": "Argentina"},
            {"name": "ModoShop", "company": "Modo Digital SRL", "country": "Colombia"},
        ]

        for client_data in clients_data:
            client = Client(
                id=str(uuid.uuid4()),
                assigned_consultant_id=editor.id,
                **client_data,
            )
            db.add(client)
            await db.flush()

            for platform, platform_enum in [("google", Platform.google), ("meta", Platform.meta)]:
                account = AdAccount(
                    id=str(uuid.uuid4()),
                    client_id=client.id,
                    platform=platform_enum,
                    account_id=f"{platform}_{client.id[:8]}",
                    account_name=f"{client.name} — {platform.title()} Ads",
                    currency="USD",
                    timezone="America/Argentina/Buenos_Aires",
                )
                db.add(account)
                await db.flush()

                campaign_names = [
                    f"[{platform.upper()}] Brand — Búsqueda",
                    f"[{platform.upper()}] Remarketing — Carrito abandonado",
                    f"[{platform.upper()}] Prospecting — Intereses",
                    f"[{platform.upper()}] Performance Max",
                ]

                for camp_name in campaign_names:
                    campaign = Campaign(
                        id=str(uuid.uuid4()),
                        ad_account_id=account.id,
                        platform_campaign_id=f"{platform}_{uuid.uuid4().hex[:8]}",
                        name=camp_name,
                        status=CampaignStatus.active,
                        objective="CONVERSIONS",
                        budget_daily=random.uniform(50, 300),
                        source="api",
                    )
                    db.add(campaign)
                    await db.flush()

                    # 90 days of metrics
                    base_spend = random.uniform(30, 200)
                    base_roas = random.uniform(1.5, 6.0)

                    for i in range(90):
                        metric_date = date.today() - timedelta(days=90 - i)
                        spend = base_spend * random.uniform(0.7, 1.3)
                        impressions = int(spend * random.uniform(800, 2000))
                        clicks = int(impressions * random.uniform(0.01, 0.05))
                        conversions = spend * random.uniform(0.01, 0.08)
                        revenue = spend * base_roas * random.uniform(0.8, 1.2)
                        purchases = conversions * random.uniform(0.6, 1.0)
                        ctr = clicks / impressions * 100 if impressions > 0 else 0
                        cpc = spend / clicks if clicks > 0 else 0
                        cpm = spend / impressions * 1000 if impressions > 0 else 0
                        roas = revenue / spend if spend > 0 else 0
                        cpa = spend / conversions if conversions > 0 else 0

                        metric = CampaignMetric(
                            id=str(uuid.uuid4()),
                            campaign_id=campaign.id,
                            date=metric_date,
                            impressions=impressions,
                            clicks=clicks,
                            ctr=round(ctr, 4),
                            cpc=round(cpc, 4),
                            cpm=round(cpm, 4),
                            spend=round(spend, 2),
                            conversions=round(conversions, 2),
                            cpa=round(cpa, 2),
                            roas=round(roas, 4),
                            purchases=round(purchases, 2),
                            add_to_cart=round(conversions * random.uniform(1.5, 3.0), 2),
                            checkout_initiated=round(conversions * random.uniform(1.1, 1.5), 2),
                            reach=int(impressions * random.uniform(0.4, 0.8)),
                            frequency=round(random.uniform(1.2, 3.5), 2),
                            revenue=round(revenue, 2),
                        )
                        db.add(metric)

        await db.commit()
        print("✓ Seed completado")
        print(f"  Admin: admin@pticonsultingpartner.com / Admin1234!")
        print(f"  Consultor: consultor@pticonsultingpartner.com / Editor1234!")
        print(f"  Clientes: TiendaMax (Argentina), ModoShop (Colombia)")


if __name__ == "__main__":
    asyncio.run(seed())
