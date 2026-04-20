from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from jose import jwt
import secrets
import uuid

from database import get_db
from models import User, UserRole, RefreshToken, ClientUser
from schemas import (
    LoginRequest, TokenResponse, UserOut, RefreshRequest,
    InviteRequest, AcceptInviteRequest, UserCreate
)
from dependencies import get_current_user, require_editor_or_admin
from config import settings
from passlib.context import CryptContext
from services.email_service import send_invite_email

router = APIRouter(prefix="/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": user_id, "exp": expire}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token_value() -> str:
    return secrets.token_urlsafe(64)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email, User.is_active == True))
    user = result.scalar_one_or_none()
    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")

    access_token = create_access_token(user.id)
    refresh_value = create_refresh_token_value()
    expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    rt = RefreshToken(user_id=user.id, token=refresh_value, expires_at=expires_at)
    db.add(rt)
    await db.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_value, user=UserOut.from_orm(user))


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token == body.refresh_token,
            RefreshToken.expires_at > datetime.utcnow(),
        )
    )
    rt = result.scalar_one_or_none()
    if not rt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido o expirado")

    user_result = await db.execute(select(User).where(User.id == rt.user_id, User.is_active == True))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario no encontrado")

    # Rotate refresh token
    await db.delete(rt)
    new_refresh = create_refresh_token_value()
    new_rt = RefreshToken(
        user_id=user.id,
        token=new_refresh,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(new_rt)
    await db.commit()

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=new_refresh,
        user=UserOut.from_orm(user),
    )


@router.post("/logout")
async def logout(
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(RefreshToken).where(RefreshToken.token == body.refresh_token))
    rt = result.scalar_one_or_none()
    if rt:
        await db.delete(rt)
        await db.commit()
    return {"message": "Sesión cerrada"}


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return UserOut.from_orm(current_user)


@router.post("/invite")
async def invite_user(
    body: InviteRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    existing = await db.execute(select(User).where(User.email == body.email))
    user = existing.scalar_one_or_none()

    invite_token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=48)

    if not user:
        user = User(
            id=str(uuid.uuid4()),
            email=body.email,
            name=body.name,
            role=body.role,
            invite_token=invite_token,
            invite_expires_at=expires_at,
            is_active=False,
        )
        db.add(user)
        await db.flush()
    else:
        user.invite_token = invite_token
        user.invite_expires_at = expires_at

    # Link to client
    existing_membership = await db.execute(
        select(ClientUser).where(ClientUser.client_id == body.client_id, ClientUser.user_id == user.id)
    )
    if not existing_membership.scalar_one_or_none():
        cu = ClientUser(client_id=body.client_id, user_id=user.id)
        db.add(cu)

    await db.commit()

    # Get client name for email
    from models import Client
    client_result = await db.execute(select(Client).where(Client.id == body.client_id))
    client = client_result.scalar_one_or_none()
    client_name = client.name if client else "PTI Analytics"

    background_tasks.add_task(send_invite_email, body.email, body.name, invite_token, client_name)
    return {"message": "Invitación enviada", "token": invite_token}


@router.post("/accept-invite/{token}")
async def accept_invite(
    token: str,
    body: AcceptInviteRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(
            User.invite_token == token,
            User.invite_expires_at > datetime.utcnow(),
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=400, detail="Link inválido o expirado")

    user.hashed_password = hash_password(body.password)
    if body.name:
        user.name = body.name
    user.is_active = True
    user.invite_token = None
    user.invite_expires_at = None
    await db.commit()

    return {"message": "Cuenta activada. Ya podés iniciar sesión."}


@router.get("/google/connect")
async def google_connect(client_id: str, current_user: User = Depends(get_current_user)):
    from services.google_ads import GoogleAdsService
    url = GoogleAdsService.get_auth_url(client_id)
    return {"url": url}


@router.get("/google/callback")
async def google_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    from services.google_ads import GoogleAdsService
    await GoogleAdsService.handle_callback(code, state, db)
    return {"message": "Google Ads conectado exitosamente", "client_id": state}


@router.get("/meta/connect")
async def meta_connect(client_id: str, current_user: User = Depends(get_current_user)):
    from services.meta_ads import MetaAdsService
    url = MetaAdsService.get_auth_url(client_id)
    return {"url": url}


@router.get("/meta/callback")
async def meta_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    from services.meta_ads import MetaAdsService
    await MetaAdsService.handle_callback(code, state, db)
    return {"message": "Meta Ads conectado exitosamente", "client_id": state}
