from uuid import UUID

from pydantic import BaseModel, Field


class ConversationTransfer(BaseModel):
    target_user_id: UUID
    note: str | None = Field(default=None, max_length=2000)
