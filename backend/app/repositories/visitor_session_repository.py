from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.visitor_session import VisitorSession


async def create_visitor_session(
    session: VisitorSession, db: AsyncSession
) -> VisitorSession:

    db.add(session)
    await db.flush()
    await db.refresh(session)

    return session


async def get_visitor_session_by_id(
    session_id: UUID, db: AsyncSession
) -> VisitorSession | None:

    return await db.get(VisitorSession, session_id)
