from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message, SenderType


async def get_last_staff_message(conversation_id: UUID, db: AsyncSession) -> Message | None:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.sender_type == SenderType.STAFF)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(1)
    )
    return await db.scalar(statement)


async def create_message(message: Message, db: AsyncSession) -> Message:
    db.add(message)
    await db.flush()
    await db.refresh(message)
    return message


async def get_message_by_id(message_id: UUID, db: AsyncSession) -> Message | None:
    return await db.get(Message, message_id)


async def get_message_by_client_id(
    conversation_id: UUID, client_message_id: UUID, db: AsyncSession
) -> Message | None:
    statement = select(Message).where(
        Message.conversation_id == conversation_id,
        Message.client_message_id == client_message_id,
    )

    result = await db.execute(statement)
    return result.scalar_one_or_none()


async def get_conversation_messages(
    conversation_id: UUID, db: AsyncSession
) -> list[Message]:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )

    result = await db.execute(statement)
    return list(result.scalars().all())
