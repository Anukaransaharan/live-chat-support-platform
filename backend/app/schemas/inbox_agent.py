from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class InboxAgentCreate(BaseModel):
    user_id: UUID


class InboxAgentResponse(BaseModel):
    inbox_id: UUID
    user_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)