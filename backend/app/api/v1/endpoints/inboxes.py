from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.schemas.inbox import InboxCreate, InboxResponse
from app.services.inbox_service import add_inbox
from app.services.inbox_service import get_inbox_details, list_inboxes
from app.utils.auth_helpers import check_admin_role
from app.schemas.inbox import InboxUpdate
from app.services.inbox_service import edit_inbox
from app.schemas.inbox import InboxStatusUpdate
from app.services.inbox_service import update_inbox_status
from app.services.inbox_service import generate_widget_snippet

router = APIRouter(prefix="/inboxes", tags=["Inboxes"])


@router.post("", response_model=InboxResponse, status_code=status.HTTP_201_CREATED)
async def create_inbox(
    data: InboxCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await add_inbox(data, db)


@router.get("", response_model=list[InboxResponse], status_code=status.HTTP_200_OK)
async def get_inboxes(
    db: AsyncSession = Depends(get_db), admin: User = Depends(check_admin_role)
):
    return await list_inboxes(db)


@router.get("/{inbox_id}", response_model=InboxResponse, status_code=status.HTTP_200_OK)
async def get_inbox(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await get_inbox_details(inbox_id, db)


@router.patch(
    "/{inbox_id}", response_model=InboxResponse, status_code=status.HTTP_200_OK
)
async def update_inbox(
    inbox_id: UUID,
    data: InboxUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await edit_inbox(inbox_id, data, db)


@router.patch(
    "/{inbox_id}/status", response_model=InboxResponse, status_code=status.HTTP_200_OK
)
async def change_inbox_status(
    inbox_id: UUID,
    data: InboxStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await update_inbox_status(inbox_id, data.is_active, db)

@router.get("/{inbox_id}/snippet")
async def get_widget_snippet(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role)
):
    return await generate_widget_snippet(inbox_id, db)
