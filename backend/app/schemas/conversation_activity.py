from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.conversation_activity import ActivityEventType


class ConversationActivityResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    actor_id: UUID | None
    previous_agent_id: UUID | None
    target_agent_id: UUID | None
    event_type: ActivityEventType
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
