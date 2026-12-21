from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.inbox_repository import get_by_id

from app.models.visitor import Visitor
from app.models.conversation import Conversation, ConversationStatus

# from app.repositories.inbox_repository import get_inbox_by_id
from app.repositories.conversation_repository import (
    create_conversation,
    get_visitor_conversations,
    update_conversation,
)
from uuid import UUID
from app.models.user import User
from app.schemas.conversation import ConversationFilter
from app.repositories.conversation_repository import get_staff_conversations
from app.utils.conversation_helpers import check_staff_conversation_access


async def start_conversation(visitor: Visitor, db: AsyncSession) -> Conversation:

    inbox = await get_by_id(visitor.inbox_id, db)

    if not inbox:
        raise HTTPException(404, "Inbox not found")

    if not inbox.is_active:
        raise HTTPException(403, "Inbox is disabled")

    conversation = Conversation(
        inbox_id=visitor.inbox_id, visitor_id=visitor.id, status=ConversationStatus.OPEN
    )

    try:
        conversation = await create_conversation(conversation, db)

        await db.commit()
        return conversation

    except Exception:
        await db.rollback()
        raise


async def list_visitor_conversations(
    visitor: Visitor, db: AsyncSession
) -> list[Conversation]:

    return await get_visitor_conversations(visitor.id, db)


async def list_staff_conversations(
    user: User,
    db: AsyncSession,
    scope: ConversationFilter,
    inbox_id: UUID | None = None,
    status: ConversationStatus | None = None,
) -> list[Conversation]:

    return await get_staff_conversations(
        user=user, db=db, scope=scope, inbox_id=inbox_id, status=status
    )


async def update_conversation_status(
    conversation_id: UUID, status: ConversationStatus, user: User, db: AsyncSession
) -> Conversation:
    conversation = await check_staff_conversation_access(conversation_id, user, db)
    if conversation.status == status:
        return conversation

    conversation.status = status
    conversation.resolved_at = (
        datetime.now(timezone.utc) if status == ConversationStatus.RESOLVED else None
    )

    try:
        conversation = await update_conversation(conversation, db)
        await db.commit()
        return conversation
    except Exception:
        await db.rollback()
        raise
