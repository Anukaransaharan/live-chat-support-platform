from uuid import UUID
from datetime import datetime
from typing import Annotated
from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    HttpUrl,
    AfterValidator
)

from app.utils.origin_helpers import validate_origins


AllowedOrigins = Annotated[
    list[str],
    AfterValidator(validate_origins)
]


class InboxCreate(BaseModel):

    name: str = Field(min_length=1, max_length=150)
    website_url: HttpUrl
    allowed_origins: AllowedOrigins = Field(min_length=1)

    greeting_message: str = Field(
        default="Hello! How can we help you?",
        max_length=1000
    )

    theme_color: str = Field(
        default="#2563EB",
        pattern=r"^#[0-9a-fA-F]{6}$"
    )

    auto_assignment: bool = True
    pre_chat_enabled: bool = False


class InboxResponse(BaseModel):

    id: UUID
    name: str
    website_url: str
    allowed_origins: list[str]
    widget_key: UUID
    greeting_message: str
    theme_color: str
    is_active: bool
    auto_assignment: bool
    pre_chat_enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InboxUpdate(BaseModel):

    name: str | None = Field(
        default=None, min_length=1, max_length=150
    )

    website_url: HttpUrl | None = None

    allowed_origins: AllowedOrigins | None = Field(
        default=None, min_length=1
    )

    greeting_message: str | None = Field(
        default=None, max_length=1000
    )

    theme_color: str | None = Field(
        default=None,
        pattern=r"^#[0-9a-fA-F]{6}$"
    )

    auto_assignment: bool | None = None
    pre_chat_enabled: bool | None = None


class InboxStatusUpdate(BaseModel):

    is_active: bool