from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.inbox import Inbox
from app.schemas.inbox import InboxCreate
from app.repositories.inbox_repository import create_inbox
from app.repositories.inbox_repository import get_all_inboxes, get_by_id
from app.schemas.inbox import InboxUpdate
from app.repositories.inbox_repository import update_inbox
from app.core.config import settings
from app.models.user import User, UserRole

from app.repositories.inbox_repository import (
    get_all_inboxes,
    get_agent_inboxes
)


async def add_inbox(data: InboxCreate, db: AsyncSession) -> Inbox:

    inbox = Inbox(
        name=data.name,
        website_url=str(data.website_url),
        allowed_origins=data.allowed_origins,
        greeting_message=data.greeting_message,
        theme_color=data.theme_color,
        auto_assignment=data.auto_assignment,
        pre_chat_enabled=data.pre_chat_enabled,
        is_active=True,
    )

    try:
        inbox = await create_inbox(inbox, db)
        await db.commit()

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create inbox due to a data conflict",
        )

    return inbox


async def list_inboxes(user: User, db: AsyncSession) -> list[Inbox]:

    if user.role == UserRole.ADMIN:
        return await get_all_inboxes(db)

    if user.all_inbox_access:
        return await get_all_inboxes(db)

    return await get_agent_inboxes(user.id, db)


async def get_inbox_details(inbox_id: UUID, db: AsyncSession) -> Inbox:

    inbox = await get_by_id(inbox_id, db)

    if not inbox:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Inbox not found"
        )

    return inbox


async def edit_inbox(inbox_id: UUID, data: InboxUpdate, db: AsyncSession) -> Inbox:

    inbox = await get_inbox_details(inbox_id, db)

    update_data = data.model_dump(exclude_none=True, mode="json")

    for field, value in update_data.items():
        setattr(inbox, field, value)

    try:
        inbox = await update_inbox(inbox, db)
        await db.commit()

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update inbox due to a data conflict",
        )

    return inbox


async def update_inbox_status(
    inbox_id: UUID, is_active: bool, db: AsyncSession
) -> Inbox:
    inbox = await get_inbox_details(inbox_id, db)
    inbox.is_active = is_active

    try:
        inbox = await update_inbox(inbox, db)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update inbox status due to a data conflict",
        )

    return inbox


async def generate_widget_snippet(inbox_id: UUID, db: AsyncSession) -> dict:

    inbox = await get_inbox_details(inbox_id, db)

    snippet = (
        f'<script src="{settings.WIDGET_HOST}/widget.js" '
        f'data-widget-key="{inbox.widget_key}" '
        f'data-api-url="{settings.API_HOST}" '
        f"async></script>"
    )

    return {"inbox_id": inbox.id, "widget_key": inbox.widget_key, "snippet": snippet}
