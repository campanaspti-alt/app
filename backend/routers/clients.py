from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import Optional
import uuid

from database import get_db
from models import (
    Client, ClientUser, User, UserRole, AdAccount, OAuthToken,
    SyncLog, SyncStatus, ImportFile, Campaign, CampaignMetric
)
from schemas import (
    ClientCreate, ClientUpdate, ClientOut, ClientListOut, AdAccountOut,
    SyncLogOut, SyncJobResponse, ExcelImportResponse, SheetsImportRequest,
    ImportConfirmRequest, ImportFileOut, ColumnMappingRequest
)
from dependencies import get_current_user, require_editor_or_admin, check_client_access

router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=list[ClientListOut])
async def list_clients(
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Client).where(Client.is_active == True)

    if current_user.role == UserRole.viewer:
        subq = select(ClientUser.client_id).where(ClientUser.user_id == current_user.id)
        query = query.where(Client.id.in_(subq))

    if search:
        query = query.where(
            or_(Client.name.ilike(f"%{search}%"), Client.company.ilike(f"%{search}%"))
        )

    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    clients = result.scalars().all()

    out = []
    for c in clients:
        # Check platform connections
        tokens_result = await db.execute(select(OAuthToken).where(OAuthToken.client_id == c.id))
        tokens = tokens_result.scalars().all()
        platforms = {t.platform for t in tokens}

        # Last sync
        sync_result = await db.execute(
            select(SyncLog)
            .where(SyncLog.client_id == c.id, SyncLog.status == SyncStatus.success)
            .order_by(SyncLog.created_at.desc())
            .limit(1)
        )
        last_sync_log = sync_result.scalar_one_or_none()

        out.append(ClientListOut(
            id=c.id,
            name=c.name,
            company=c.company,
            country=c.country,
            is_active=c.is_active,
            has_google="google" in [str(p) for p in platforms],
            has_meta="meta" in [str(p) for p in platforms],
            last_sync=last_sync_log.created_at if last_sync_log else None,
            created_at=c.created_at,
        ))
    return out


@router.post("", response_model=ClientOut)
async def create_client(
    body: ClientCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    client = Client(id=str(uuid.uuid4()), **body.dict())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientOut.from_orm(client)


@router.get("/{client_id}", response_model=ClientOut)
async def get_client(
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
):
    return ClientOut.from_orm(client)


@router.put("/{client_id}", response_model=ClientOut)
async def update_client(
    body: ClientUpdate,
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    for field, value in body.dict(exclude_none=True).items():
        setattr(client, field, value)
    await db.commit()
    await db.refresh(client)
    return ClientOut.from_orm(client)


@router.delete("/{client_id}")
async def delete_client(
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    client.is_active = False
    await db.commit()
    return {"message": "Cliente desactivado"}


@router.get("/{client_id}/accounts", response_model=list[AdAccountOut])
async def get_accounts(
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AdAccount).where(AdAccount.client_id == client.id))
    return [AdAccountOut.from_orm(a) for a in result.scalars().all()]


@router.post("/{client_id}/sync")
async def trigger_sync(
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    from tasks import sync_client_task
    job = sync_client_task.delay(client.id)
    return SyncJobResponse(job_id=job.id, status="queued", message="Sync iniciado")


@router.get("/{client_id}/sync-status")
async def sync_status(
    client: Client = Depends(check_client_access),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SyncLog)
        .where(SyncLog.client_id == client.id)
        .order_by(SyncLog.created_at.desc())
        .limit(10)
    )
    logs = result.scalars().all()
    return [SyncLogOut.from_orm(l) for l in logs]


# --- Import endpoints ---

@router.post("/{client_id}/import/excel/preview", response_model=ExcelImportResponse)
async def preview_excel_import(
    client_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    await check_client_access(client_id, current_user, db)
    if not file.filename.endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(status_code=400, detail="Formato no soportado. Usar .xlsx, .xls o .csv")

    file_bytes = await file.read()
    from services.import_service import ImportService
    service = ImportService(client_id, db)

    if file.filename.endswith(".csv"):
        import pandas as pd, io
        df = pd.read_csv(io.BytesIO(file_bytes))
        file_bytes_for_preview = file_bytes
    else:
        file_bytes_for_preview = file_bytes

    return await service.preview_excel(file_bytes_for_preview, file.filename)


@router.post("/{client_id}/import/sheets/preview", response_model=ExcelImportResponse)
async def preview_sheets_import(
    client_id: str,
    body: SheetsImportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    await check_client_access(client_id, current_user, db)
    from services.import_service import ImportService
    service = ImportService(client_id, db)
    return await service.preview_sheets(body.sheet_url, body.sheet_name)


@router.post("/{client_id}/import/confirm")
async def confirm_import(
    client_id: str,
    body: ImportConfirmRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    await check_client_access(client_id, current_user, db)
    from services.import_service import ImportService
    service = ImportService(client_id, db)
    mapping_dict = body.column_mapping.dict(exclude_none=True)
    result = await service.confirm_import(body.import_id, mapping_dict, body.platform)
    return result


@router.get("/{client_id}/import/history", response_model=list[ImportFileOut])
async def import_history(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await check_client_access(client_id, current_user, db)
    result = await db.execute(
        select(ImportFile)
        .where(ImportFile.client_id == client_id)
        .order_by(ImportFile.created_at.desc())
        .limit(20)
    )
    return [ImportFileOut.from_orm(f) for f in result.scalars().all()]


@router.delete("/accounts/{account_id}")
async def disconnect_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_editor_or_admin),
):
    result = await db.execute(select(AdAccount).where(AdAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    # Remove OAuth token
    await db.execute(
        select(OAuthToken).where(
            OAuthToken.client_id == account.client_id,
            OAuthToken.platform == account.platform,
        )
    )
    account.is_active = False
    await db.commit()
    return {"message": "Cuenta desconectada"}
