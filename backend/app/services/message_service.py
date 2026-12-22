from uuid import UUID
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.message import Message, SenderType
from app.models.conversation import ConversationStatus
from app.models.conversation_activity import ActivityEventType
from app.services.conversation_activity_service import record_activity
from app.websockets.staff_activity import notify_staff
from app.models.user import User
from app.models.visitor import Visitor
from app.schemas.message import MessageCreate

from app.repositories.message_repository import (
    create_message,
    get_last_staff_message,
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
    conversation_id: UUID,
    data: MessageCreate,
    sender: User | Visitor,
    sender_type: str,
    db: AsyncSession,
) -> tuple[Message, bool]:

    if sender_type == SenderType.STAFF:
        conversation = await check_staff_conversation_access(
            conversation_id, sender, db
        )
        sender_type = SenderType.STAFF
        sender_name = sender.name
        sender_user_id = sender.id
        sender_visitor_id = None

    elif sender_type == SenderType.VISITOR:
        conversation = await check_visitor_conversation_access(
            conversation_id, sender, db
        )
        sender_type = SenderType.VISITOR
        sender_name = sender.name or "Anonymous"
        sender_user_id = None
        sender_visitor_id = sender.id
    else:
        raise HTTPException(403, "Invalid sender type")

    content = data.content.strip()

    if not content:
        raise HTTPException(422, "Message cannot be empty")

    sender_id = sender.id

    existing_message = await get_message_by_client_id(
        conversation_id, data.client_message_id, db
    )

    if existing_message:
        message = validate_existing_message(
            existing_message, sender_type, sender_id, content
        )
        return message, False

    message = Message(
        conversation_id=conversation_id,
        sender_type=sender_type,
        sender_name=sender_name,
        sender_user_id=sender_user_id,
        sender_visitor_id=sender_visitor_id,
        content=content,
        client_message_id=data.client_message_id,
    )

    activity = None
    previous_message = None
    try:
        # Serialize sends with status changes so a resolved chat cannot accept a new visitor reply.
        await db.refresh(conversation, with_for_update=True)
        if sender_type == SenderType.VISITOR and conversation.status == ConversationStatus.RESOLVED:
            raise HTTPException(409, "This conversation is closed.")
        if sender_type == SenderType.STAFF:
            previous_message = await get_last_staff_message(conversation_id, db)
            message.created_at = func.clock_timestamp()

        message = await create_message(message, db)

        conversation.last_message_at = datetime.now(timezone.utc)

        if previous_message is not None and previous_message.sender_user_id != sender_id:
            activity = await record_activity(
                conversation_id, ActivityEventType.RESPONDER_CHANGED, db,
                actor_id=sender_id, previous_agent_id=previous_message.sender_user_id,
                target_agent_id=sender_id,
            )

        await db.commit()

    except IntegrityError:
        await db.rollback()

        existing_message = await get_message_by_client_id(
            conversation_id, data.client_message_id, db
        )

        if existing_message:
            message = validate_existing_message(
                existing_message, sender_type, sender_id, content
            )
            return message, False

        raise

    except Exception:
        await db.rollback()
        raise

    if activity:
        await notify_staff(activity)
    return message, True


async def get_message_history(
    conversation_id: UUID, sender: User | Visitor, db: AsyncSession
) -> list[Message]:

    if isinstance(sender, User):
        await check_staff_conversation_access(conversation_id, sender, db)
    else:
        await check_visitor_conversation_access(conversation_id, sender, db)

    return await get_conversation_messages(conversation_id, db)
