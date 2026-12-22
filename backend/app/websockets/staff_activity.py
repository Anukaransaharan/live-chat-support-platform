import logging
from uuid import UUID

from fastapi import WebSocket, WebSocketException

from app.core.database import AsyncSessionLocal
from app.models.conversation_activity import ConversationActivity
from app.schemas.conversation_activity import ConversationActivityResponse
from app.websockets.authentication import authenticate_staff, check_websocket_access


logger = logging.getLogger(__name__)
staff_connections: dict[UUID, set[WebSocket]] = {}


async def notify_staff(activity: ConversationActivity | ConversationActivityResponse):
    conversation_id = activity.conversation_id
    connections = staff_connections.get(conversation_id)
    if not connections:
        return

    data = ConversationActivityResponse.model_validate(activity).model_dump(mode="json")
    for socket in connections.copy():
        try:
            async with AsyncSessionLocal() as db:
                user = await authenticate_staff(socket.query_params["token"], db)
                await check_websocket_access(conversation_id, user, "staff", db)
            await socket.send_json({"event": "conversation_activity", "data": data})
        except (WebSocketException, RuntimeError, OSError):
            connections.discard(socket)
        except Exception:
            logger.exception("Could not deliver staff activity for %s", conversation_id)
