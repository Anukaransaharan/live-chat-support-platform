from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation, ConversationStatus
from app.models.conversation import Conversation
from app.models.user import User, UserRole
from app.models.inbox_agent import InboxAgent
from app.models.conversation import ConversationStatus
from app.schemas.conversation import ConversationFilter


async def create_conversation(
    conversation: Conversation, db: AsyncSession
) -> Conversation:
    db.add(conversation)
    await db.flush()
    await db.refresh(conversation)
    return conversation


async def get_conversation_by_id(
    conversation_id: UUID, db: AsyncSession
) -> Conversation | None:
    return await db.get(Conversation, conversation_id)


async def get_visitor_conversations(
    visitor_id: UUID, db: AsyncSession
) -> list[Conversation]:
    statement = (
        select(Conversation)
        .where(Conversation.visitor_id == visitor_id)
        .order_by(Conversation.created_at.desc())
    )

    result = await db.scalars(statement)
    return list(result.all())


async def update_conversation(
    conversation: Conversation, db: AsyncSession
) -> Conversation:
    await db.flush()
    await db.refresh(conversation)
    return conversation


async def get_staff_conversations(
    user: User,
    db: AsyncSession,
    scope: ConversationFilter = ConversationFilter.ALL,
    inbox_id: UUID | None = None,
    status: ConversationStatus | None = None,
) -> list[Conversation]:

    statement = select(Conversation)

    if user.role != UserRole.ADMIN and not user.all_inbox_access:
        statement = statement.join(
            InboxAgent, Conversation.inbox_id == InboxAgent.inbox_id
        ).where(InboxAgent.user_id == user.id)

    if scope == ConversationFilter.MINE:
        statement = statement.where(Conversation.assigned_to == user.id)

    elif scope == ConversationFilter.UNASSIGNED:
        statement = statement.where(Conversation.assigned_to.is_(None))

    if inbox_id is not None:
        statement = statement.where(Conversation.inbox_id == inbox_id)

    if status is not None:
        statement = statement.where(Conversation.status == status)

    statement = statement.order_by(Conversation.created_at.desc())

    result = await db.scalars(statement)
    return list(result.all())
