from uuid import UUID
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.message import Message, SenderType
from app.models.user import User
from app.models.visitor import Visitor
from app.schemas.message import MessageCreate

from app.repositories.message_repository import (
    create_message,
    get_message_by_client_id,
    get_conversation_messages,
)

from app.utils.conversation_helpers import (
    check_staff_conversation_access,
    check_visitor_conversation_access,
)


def validate_existing_message(
    message: Message, sender_type: SenderType, sender_id: UUID, content: str
) -> Message:

    existing_sender_id = (
        message.sender_user_id
        if sender_type == SenderType.STAFF
        else message.sender_visitor_id
    )

    if (
        message.sender_type != sender_type
        or existing_sender_id != sender_id
        or message.content != content
    ):
        raise HTTPException(409, "Client message ID already used")

    return message


async def send_message(
    conversation_id: UUID, data: MessageCreate, sender: User | Visitor, db: AsyncSession
) -> Message:

    if isinstance(sender, User):
        conversation = await check_staff_conversation_access(
            conversation_id, sender, db
        )
        sender_type = SenderType.STAFF
        sender_name = sender.name
        sender_user_id = sender.id
        sender_visitor_id = None

    else:
        conversation = await check_visitor_conversation_access(
            conversation_id, sender, db
        )
        sender_type = SenderType.VISITOR
        sender_name = sender.name or "Anonymous"
        sender_user_id = None
        sender_visitor_id = sender.id

    content = data.content.strip()

    if not content:
        raise HTTPException(422, "Message cannot be empty")

    sender_id = sender.id

    existing_message = await get_message_by_client_id(
        conversation_id, data.client_message_id, db
    )

    if existing_message:
        return validate_existing_message(
            existing_message, sender_type, sender_id, content
        )

    message = Message(
        conversation_id=conversation_id,
        sender_type=sender_type,
        sender_name=sender_name,
        sender_user_id=sender_user_id,
        sender_visitor_id=sender_visitor_id,
        content=content,
        client_message_id=data.client_message_id,
    )

    try:
        message = await create_message(message, db)

        conversation.last_message_at = datetime.now(timezone.utc)

        await db.commit()
        return message

    except IntegrityError:
        await db.rollback()

        existing_message = await get_message_by_client_id(
            conversation_id, data.client_message_id, db
        )

        if existing_message:
            return validate_existing_message(
                existing_message, sender_type, sender_id, content
            )

        raise

    except Exception:
        await db.rollback()
        raise


async def get_message_history(
    conversation_id: UUID, sender: User | Visitor, db: AsyncSession
) -> list[Message]:

    if isinstance(sender, User):
        await check_staff_conversation_access(conversation_id, sender, db)
    else:
        await check_visitor_conversation_access(conversation_id, sender, db)

    return await get_conversation_messages(conversation_id, db)
