from uuid import UUID
from pydantic import BaseModel

from app.schemas.pre_chat_field import PreChatFieldResponse


class WidgetConfigResponse(BaseModel):
    inbox_id: UUID
    name: str
    greeting_message: str
    theme_color: str
    pre_chat_enabled: bool
    fields: list[PreChatFieldResponse]
