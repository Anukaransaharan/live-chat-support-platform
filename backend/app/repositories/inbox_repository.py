from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.inbox import Inbox


async def create_inbox(inbox: Inbox, db: AsyncSession) -> Inbox:

    db.add(inbox)

    await db.flush()
    await db.refresh(inbox)

    return inbox


async def get_all_inboxes(db: AsyncSession) -> list[Inbox]:

    result = await db.execute(select(Inbox).order_by(Inbox.created_at.desc()))
    return list(result.scalars().all())


async def get_by_id(inbox_id: UUID, db: AsyncSession) -> Inbox | None:
    return await db.get(Inbox, inbox_id)


async def update_inbox(inbox: Inbox, db: AsyncSession) -> Inbox:

    await db.flush()
    await db.refresh(inbox)

    return inbox
