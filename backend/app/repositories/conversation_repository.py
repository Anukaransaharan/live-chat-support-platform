from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation, ConversationStatus
from app.models.inbox_agent import InboxAgent
from app.models.user import User, UserRole
from app.schemas.conversation import ConversationFilter


async def assign_if_waiting(conversation_id: UUID, agent_id: UUID, db: AsyncSession) -> bool:
    statement = (
        update(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.assigned_to.is_(None),
            Conversation.status == ConversationStatus.OPEN,
        )
        .values(assigned_to=agent_id)
        .returning(Conversation.id)
    )
    return await db.scalar(statement) is not None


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


# find the agents open conversations
async def count_agent_open_conversations(user_id: UUID, db: AsyncSession) -> int:

    statement = select(func.count(Conversation.id)).where(
        Conversation.assigned_to == user_id,
        Conversation.status == ConversationStatus.OPEN,
    )

    return await db.scalar(statement)


async def get_unassigned_conversations(db: AsyncSession) -> list[Conversation]:

    statement = (
        select(Conversation)
        .where(
            Conversation.assigned_to.is_(None),
            Conversation.status == ConversationStatus.OPEN,
        )
        .order_by(Conversation.created_at.asc())
    )

    result = await db.scalars(statement)

    return list(result.all())

