from uuid import UUID
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.inbox_agent import InboxAgent
from app.models.inbox import Inbox
from app.models.user import User, UserRole


async def get_inboxes_by_agent(user_id: UUID, db: AsyncSession) -> list[Inbox]:
    query = (
        select(Inbox)
        .join(InboxAgent, InboxAgent.inbox_id == Inbox.id)
        .where(InboxAgent.user_id == user_id)
        .order_by(Inbox.created_at.desc())
    )
    return list((await db.scalars(query)).all())


async def get_agents_by_inbox(inbox_id: UUID, db: AsyncSession) -> list[User]:
    query = (
        select(User)
        .join(InboxAgent, InboxAgent.user_id == User.id)
        .where(InboxAgent.inbox_id == inbox_id, User.role == UserRole.AGENT)
        .order_by(User.name, User.id)
    )
    return list((await db.scalars(query)).all())


async def get_inbox_agent(
    inbox_id: UUID,
    user_id: UUID,
    db: AsyncSession
) -> InboxAgent | None:

    return await db.get(
        InboxAgent,
        (inbox_id, user_id)
    )


async def create_inbox_agent(
    inbox_agent: InboxAgent,
    db: AsyncSession
) -> InboxAgent:

    db.add(inbox_agent)

    await db.flush()
    await db.refresh(inbox_agent)

    return inbox_agent


async def delete_inbox_agent(
    inbox_id: UUID, user_id: UUID, db: AsyncSession
) -> bool:
    statement = (
        delete(InboxAgent)
        .where(InboxAgent.inbox_id == inbox_id, InboxAgent.user_id == user_id)
        .returning(InboxAgent.user_id)
    )
    return await db.scalar(statement) is not None
