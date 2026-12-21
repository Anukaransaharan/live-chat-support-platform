from sqlalchemy.ext.asyncio import AsyncSession
from app.models.pre_chat_field import PreChatField


async def create_field(field: PreChatField, db: AsyncSession) -> PreChatField:

    db.add(field)

    await db.flush()
    await db.refresh(field)
    return field


from uuid import UUID
from sqlalchemy import select


async def get_inbox_fields(inbox_id: UUID, db: AsyncSession) -> list[PreChatField]:

    result = await db.execute(
        select(PreChatField)
        .where(PreChatField.inbox_id == inbox_id)
        .order_by(PreChatField.position.asc(), PreChatField.id.asc())
    )

    return list(result.scalars().all())


async def get_field_by_id(
    inbox_id: UUID, field_id: UUID, db: AsyncSession
) -> PreChatField | None:

    result = await db.execute(
        select(PreChatField).where(
            PreChatField.id == field_id, PreChatField.inbox_id == inbox_id
        )
    )

    return result.scalar_one_or_none()


async def update_field(field: PreChatField, db: AsyncSession) -> PreChatField:

    await db.flush()
    await db.refresh(field)

    return field


async def delete_field(field: PreChatField, db: AsyncSession) -> None:

    await db.delete(field)
    await db.flush()
