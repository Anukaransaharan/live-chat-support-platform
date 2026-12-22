from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole

from uuid import UUID
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.models.inbox_agent import InboxAgent


async def get_by_email(email: str, db: AsyncSession) -> User | None:

    result = await db.execute(select(User).where(User.email == email.strip().lower()))
    return result.scalar_one_or_none()


async def get_by_id(user_id: UUID, db: AsyncSession) -> User | None:
    return await db.get(User, user_id)


async def create_user(user: User, db: AsyncSession) -> User:
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def get_all_agents(db: AsyncSession) -> list[User]:

    result = await db.execute(
        select(User).where(User.role == UserRole.AGENT).order_by(User.created_at.desc())
    )
    return list(result.scalars().all())


async def delete_user(user: User, db: AsyncSession) -> None:
    await db.delete(user)


async def get_agents_for_inbox(inbox_id: UUID, db: AsyncSession) -> list[User]:

    assigned_agents = select(InboxAgent.user_id).where(InboxAgent.inbox_id == inbox_id)

    statement = select(User).where(
        User.role == UserRole.AGENT,
        User.is_active == True,
        or_(User.all_inbox_access == True, User.id.in_(assigned_agents)),
    )

    result = await db.scalars(statement)

    return list(result.all())


async def get_transfer_targets(inbox_id: UUID, db: AsyncSession):
    members = select(InboxAgent.user_id).where(InboxAgent.inbox_id == inbox_id)
    result = await db.execute(
        select(User.id, User.name, User.role)
        .where(
            User.is_active,
            or_(User.role == UserRole.ADMIN, User.all_inbox_access, User.id.in_(members)),
        )
        .order_by(User.name, User.id)
    )
    return result.mappings().all()
