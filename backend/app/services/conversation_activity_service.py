from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation_activity import ActivityEventType, ConversationActivity
from app.models.user import User
from app.repositories.conversation_activity_repository import (
    create_activity,
    get_conversation_activities,
)
from app.utils.conversation_helpers import check_staff_conversation_access


async def record_activity(
    conversation_id: UUID,
    event_type: ActivityEventType,
    db: AsyncSession,
    actor_id: UUID | None = None,
    previous_agent_id: UUID | None = None,
    target_agent_id: UUID | None = None,
    note: str | None = None,
) -> ConversationActivity:
    activity = ConversationActivity(
        conversation_id=conversation_id,
        event_type=event_type,
        actor_id=actor_id,
        previous_agent_id=previous_agent_id,
        target_agent_id=target_agent_id,
        note=note,
    )
    return await create_activity(activity, db)


async def get_activity_history(
    conversation_id: UUID, user: User, db: AsyncSession
) -> list[ConversationActivity]:
    await check_staff_conversation_access(conversation_id, user, db)
    return await get_conversation_activities(conversation_id, db)
