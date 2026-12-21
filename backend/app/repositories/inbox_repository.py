from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.inbox import Inbox
from uuid import UUID
from app.models.inbox_agent import InboxAgent


async def create_inbox(inbox: Inbox, db: AsyncSession) -> Inbox:

    db.add(inbox)

    await db.flush()
    await db.refresh(inbox)

    return inbox


async def get_all_inboxes(db: AsyncSession) -> list[Inbox]:

    result = await db.execute(select(Inbox).order_by(Inbox.created_at.desc()))
    return list(result.scalars().all())


async def get_agent_inboxes(user_id: UUID, db: AsyncSession) -> list[Inbox]:

    result = await db.execute(
        select(Inbox)
        .join(InboxAgent, Inbox.id == InboxAgent.inbox_id)
        .where(InboxAgent.user_id == user_id)
        .order_by(Inbox.created_at.desc())
    )

    return list(result.scalars().all())


async def get_by_id(inbox_id: UUID, db: AsyncSession) -> Inbox | None:
    return await db.get(Inbox, inbox_id)


async def update_inbox(inbox: Inbox, db: AsyncSession) -> Inbox:

    await db.flush()
    await db.refresh(inbox)

    return inbox


async def get_inbox_by_widget_key(widget_key: UUID, db: AsyncSession) -> Inbox | None:

    result = await db.execute(select(Inbox).where(Inbox.widget_key == widget_key))

    return result.scalar_one_or_none()
