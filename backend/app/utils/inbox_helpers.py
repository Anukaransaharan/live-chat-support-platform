from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.repositories.inbox_agent_repository import get_inbox_agent


async def check_inbox_access(inbox_id: UUID, user: User, db: AsyncSession) -> None:
    if user.role == UserRole.ADMIN or user.all_inbox_access:
        return

    if await get_inbox_agent(inbox_id, user.id, db) is None:
        raise HTTPException(403, "Inbox access denied")
