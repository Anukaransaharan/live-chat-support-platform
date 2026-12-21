from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation_activity import ConversationActivity


async def create_activity(activity: ConversationActivity, db: AsyncSession) -> ConversationActivity:
    db.add(activity)
    await db.flush()
    return activity


async def get_conversation_activities(
    conversation_id: UUID, db: AsyncSession
) -> list[ConversationActivity]:
    statement = (
        select(ConversationActivity)
        .where(ConversationActivity.conversation_id == conversation_id)
        .order_by(ConversationActivity.created_at, ConversationActivity.id)
    )
    return list((await db.scalars(statement)).all())
