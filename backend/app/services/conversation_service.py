from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation, ConversationStatus
from app.models.conversation_activity import ActivityEventType
from app.models.inbox_agent import InboxAgent
from app.models.user import User, UserRole
from app.models.visitor import Visitor
from app.repositories.conversation_repository import (
    create_conversation,
    get_staff_conversations,
    get_visitor_conversations,
    update_conversation,
)
from app.repositories.inbox_repository import get_by_id
from app.repositories.pre_chat_field_repository import get_inbox_fields
from app.repositories.visitor_repository import get_visitor_by_id
from app.schemas.conversation import ConversationFilter
from app.schemas.transfer import ConversationTransfer
from app.services.conversation_activity_service import record_activity
from app.utils.conversation_helpers import check_staff_conversation_access
from app.websockets.staff_activity import notify_staff
from app.websockets.websocket import broadcast


async def start_conversation(visitor: Visitor, db: AsyncSession) -> Conversation:

    inbox = await get_by_id(visitor.inbox_id, db)

    if not inbox:
        raise HTTPException(404, "Inbox not found")

    if not inbox.is_active:
        raise HTTPException(403, "Inbox is disabled")

    conversation = Conversation(
        inbox_id=visitor.inbox_id, visitor_id=visitor.id, status=ConversationStatus.OPEN
    )

    try:
        conversation = await create_conversation(conversation, db)

        await db.commit()
        return conversation

    except Exception:
        await db.rollback()
        raise


async def list_visitor_conversations(
    visitor: Visitor, db: AsyncSession
) -> list[Conversation]:

    return await get_visitor_conversations(visitor.id, db)


async def list_staff_conversations(
    user: User,
    db: AsyncSession,
    scope: ConversationFilter,
    inbox_id: UUID | None = None,
    status: ConversationStatus | None = None,
) -> list[Conversation]:

    return await get_staff_conversations(
        user=user, db=db, scope=scope, inbox_id=inbox_id, status=status
    )


async def get_pre_chat_answers(
    conversation_id: UUID, user: User, db: AsyncSession
) -> list[dict[str, str]]:
    conversation = await check_staff_conversation_access(conversation_id, user, db)
    visitor = await get_visitor_by_id(conversation.visitor_id, db)
    if not visitor or visitor.inbox_id != conversation.inbox_id:
        raise HTTPException(404, "Visitor not found")

    answers = visitor.pre_chat_answers
    if not answers:
        return []

    fields = await get_inbox_fields(conversation.inbox_id, db)
    # Keep historical answers even when a field was renamed or removed.
    labels = dict.fromkeys([field.label for field in fields] + list(answers))
    return [{"label": label, "value": answers[label]} for label in labels if answers.get(label)]


async def update_conversation_status(
    conversation_id: UUID, status: ConversationStatus, user: User, db: AsyncSession
) -> Conversation:
    conversation = await check_staff_conversation_access(conversation_id, user, db)
    await db.refresh(conversation, with_for_update=True)
    if conversation.status == status:
        return conversation

    previous_status = conversation.status
    conversation.status = status
    conversation.resolved_at = (
        datetime.now(timezone.utc) if status == ConversationStatus.RESOLVED else None
    )

    try:
        conversation = await update_conversation(conversation, db)
        activity = None
        if status == ConversationStatus.RESOLVED:
            activity = await record_activity(
                conversation_id, ActivityEventType.RESOLVED, db, actor_id=user.id
            )
        elif previous_status == ConversationStatus.RESOLVED:
            activity = await record_activity(
                conversation_id, ActivityEventType.REOPENED, db, actor_id=user.id
            )
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    if activity:
        await broadcast(conversation_id, {
            "event": "conversation_status",
            "data": {"conversation_id": str(conversation_id), "status": status.value},
        })
        await notify_staff(activity)
    return conversation


async def transfer_conversation(
    conversation_id: UUID, data: ConversationTransfer, user: User, db: AsyncSession
) -> Conversation:
    conversation = await check_staff_conversation_access(conversation_id, user, db)
    try:
        await db.refresh(conversation, with_for_update=True)
        # Hold shared locks on the target and any required membership until commit.
        target = await db.get(
            User, data.target_user_id, populate_existing=True, with_for_update={"read": True}
        )
        if target is None:
            raise HTTPException(404, "Target user not found")
        if not target.is_active or target.role not in (UserRole.ADMIN, UserRole.AGENT):
            raise HTTPException(400, "Target user is not eligible")

        if target.role != UserRole.ADMIN and not target.all_inbox_access:
            membership = await db.get(
                InboxAgent, (conversation.inbox_id, target.id),
                populate_existing=True, with_for_update={"read": True},
            )
            if membership is None:
                raise HTTPException(403, "Inbox access denied")

        previous_id = conversation.assigned_to
        if previous_id == target.id:
            raise HTTPException(409, "Conversation already assigned to this user")

        conversation.assigned_to = target.id
        await update_conversation(conversation, db)
        activity = await record_activity(
            conversation_id, ActivityEventType.TRANSFERRED, db,
            actor_id=user.id, previous_agent_id=previous_id,
            target_agent_id=target.id, note=data.note,
        )
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    await notify_staff(activity)
    return conversation
