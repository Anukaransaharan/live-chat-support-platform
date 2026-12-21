from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.conversation import ConversationStatus


class ConversationResponse(BaseModel):
    id: UUID
    inbox_id: UUID
    visitor_id: UUID
    assigned_to: UUID | None
    status: ConversationStatus
    last_message_sequence: int
    last_message_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationStatusUpdate(BaseModel):
    status: ConversationStatus


from enum import Enum


class ConversationFilter(str, Enum):
    MINE = "mine"
    UNASSIGNED = "unassigned"
    ALL = "all"
