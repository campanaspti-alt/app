from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from database import get_db
from models import User, UserRole, Client, SyncLog, SyncStatus
from schemas import UserOut, UserCreate, UserUpdate, SystemHealth
from dependencies import get_current_user, require_admin
from routers.auth import hash_password
import uuid

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
async def list_users(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset((page - 1) * limit).limit(limit)
    )
    return [UserOut.from_orm(u) for u in result.scalars().all()]


@router.post("/users", response_model=UserOut)
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email ya registrado")
    user = User(
        id=str(uuid.uuid4()),
        email=body.email,
        name=body.name,
        role=body.role,
        hashed_password=hash_password(body.password),
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserOut.from_orm(user)


@router.put("/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: str,
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    for field, value in body.dict(exclude_none=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return UserOut.from_orm(user)


@router.put("/users/{user_id}/role", response_model=UserOut)
async def change_role(
    user_id: str,
    role: UserRole,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    user.role = role
    await db.commit()
    await db.refresh(user)
    return UserOut.from_orm(user)


@router.get("/sync-status")
async def sync_status_all(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(
        select(
            SyncLog.client_id,
            SyncLog.platform,
            SyncLog.status,
            SyncLog.records_synced,
            SyncLog.error_msg,
            SyncLog.created_at,
            Client.name.label("client_name"),
        )
        .join(Client, Client.id == SyncLog.client_id)
        .order_by(SyncLog.created_at.desc())
        .limit(100)
    )
    return [
        {
            "client_id": r.client_id,
            "client_name": r.client_name,
            "platform": r.platform,
            "status": str(r.status).replace("SyncStatus.", ""),
            "records_synced": r.records_synced,
            "error_msg": r.error_msg,
            "created_at": r.created_at,
        }
        for r in result.fetchall()
    ]


@router.get("/health", response_model=SystemHealth)
async def health(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    import redis.asyncio as aioredis
    from config import settings

    db_ok = "ok"
    try:
        await db.execute(select(func.now()))
    except Exception as e:
        db_ok = f"error: {e}"

    redis_ok = "ok"
    try:
        r = await aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
    except Exception as e:
        redis_ok = f"error: {e}"

    total_clients = (await db.execute(select(func.count(Client.id)))).scalar() or 0
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0

    return SystemHealth(
        status="ok" if db_ok == "ok" and redis_ok == "ok" else "degraded",
        database=db_ok,
        redis=redis_ok,
        celery="unknown",
        total_clients=total_clients,
        total_users=total_users,
    )
