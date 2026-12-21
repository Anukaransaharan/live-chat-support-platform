from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict

from app.models.message import SenderType


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    client_message_id: UUID


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_type: SenderType
    sender_user_id: UUID | None
    sender_visitor_id: UUID | None
    sender_name: str
    content: str
    client_message_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
