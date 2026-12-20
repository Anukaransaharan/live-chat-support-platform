from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole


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
