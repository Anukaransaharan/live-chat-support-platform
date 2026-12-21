from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from app.models.pre_chat_field import FieldType


class PreChatFieldCreate(BaseModel):
    label: str = Field(min_length=1, max_length=150)
    field_type: FieldType
    is_required: bool = False
    options: list[str] = Field(default_factory=list)
    position: int = Field(default=0, ge=0)


class PreChatFieldUpdate(BaseModel):
    label: str | None = Field(
        default=None, min_length=1, max_length=150
    )
    field_type: FieldType | None = None
    is_required: bool | None = None
    options: list[str] | None = None
    position: int | None = Field(default=None, ge=0)


class PreChatFieldResponse(BaseModel):
    id: UUID
    inbox_id: UUID
    label: str
    field_type: FieldType
    is_required: bool
    options: list[str]
    position: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)