from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.widget_helpers import validate_widget_key, check_allowed_origin

from app.repositories.pre_chat_field_repository import get_inbox_fields

from app.schemas.widget import WidgetConfigResponse


async def get_widget_config(
    widget_key: UUID, origin: str | None, db: AsyncSession
) -> WidgetConfigResponse:

    inbox = await validate_widget_key(widget_key, db)

    check_allowed_origin(inbox, origin)

    fields = []

    if inbox.pre_chat_enabled:
        fields = await get_inbox_fields(inbox.id, db)

    return WidgetConfigResponse(
        inbox_id=inbox.id,
        name=inbox.name,
        greeting_message=inbox.greeting_message,
        theme_color=inbox.theme_color,
        pre_chat_enabled=inbox.pre_chat_enabled,
        fields=fields,
    )
