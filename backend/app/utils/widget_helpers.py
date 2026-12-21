from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inbox import Inbox
from app.repositories.inbox_repository import get_inbox_by_widget_key


async def validate_widget_key(widget_key: UUID, db: AsyncSession) -> Inbox:

    inbox = await get_inbox_by_widget_key(widget_key, db)

    if not inbox:
        raise HTTPException(status_code=404, detail="Invalid widget key")

    if not inbox.is_active:
        raise HTTPException(status_code=403, detail="Inbox is disabled")

    return inbox


def check_allowed_origin(inbox: Inbox, origin: str | None) -> None:

    if not origin or origin not in inbox.allowed_origins:
        raise HTTPException(status_code=403, detail="Origin not allowed")
