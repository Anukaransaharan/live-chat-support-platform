from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.user import User
from app.models.visitor import Visitor
from app.repositories.conversation_repository import get_conversation_by_id
from app.utils.inbox_helpers import check_inbox_access


async def _get_conversation(conversation_id: UUID, db: AsyncSession) -> Conversation:
    conversation = await get_conversation_by_id(conversation_id, db)
    if conversation is None:
        raise HTTPException(404, "Conversation not found")
    return conversation


async def check_staff_conversation_access(
    conversation_id: UUID, user: User, db: AsyncSession
) -> Conversation:
    conversation = await _get_conversation(conversation_id, db)
    await check_inbox_access(conversation.inbox_id, user, db)
    return conversation


async def check_visitor_conversation_access(
    conversation_id: UUID, visitor: Visitor, db: AsyncSession
) -> Conversation:
    conversation = await _get_conversation(conversation_id, db)
    if conversation.visitor_id != visitor.id or conversation.inbox_id != visitor.inbox_id:
        raise HTTPException(403, "Conversation access denied")
    return conversation
