from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.visitor import Visitor

async def create_visitor(visitor: Visitor, db: AsyncSession) -> Visitor:

    db.add(visitor)
    await db.flush()
    await db.refresh(visitor)

    return visitor


async def get_visitor_by_id(visitor_id: UUID, db: AsyncSession) -> Visitor | None:

    return await db.get(Visitor, visitor_id)
