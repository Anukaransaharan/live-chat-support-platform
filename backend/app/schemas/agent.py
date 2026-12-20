from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, ConfigDict, StrictBool, model_validator
from app.models.user import UserRole


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)
    all_inbox_access: bool = False
    max_open_chats: int = Field(default=5, gt=0)


class AgentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = Field(default=None, max_length=255)
    all_inbox_access: StrictBool | None = None
    max_open_chats: int | None = Field(default=None, strict=True, gt=0, le=2147483647)

    @model_validator(mode="after")
    def validate_changes(self):
        changes = self.model_dump(exclude_unset=True)
        if not changes or None in changes.values():
            raise ValueError("Provide at least one field and omit null values")
        return self


class AgentStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class AgentResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    all_inbox_access: bool
    max_open_chats: int

    model_config = ConfigDict(from_attributes=True)
