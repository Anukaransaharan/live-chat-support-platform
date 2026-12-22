"""Publish committed conversation changes. Call only after db.commit() succeeds."""

import json
import logging
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from redis.exceptions import RedisError

from app.core.redis import redis_client
from app.models.conversation import ConversationStatus
from app.schemas.message import MessageResponse

logger = logging.getLogger(__name__)


def prepare_event(conversation_id: UUID, event: str, data: dict) -> tuple[str, dict]:
    """Use the same channel and public field checks on both sides of Redis."""
    if not isinstance(data, dict):
        raise ValueError("Expected event data")
    if str(data.get("conversation_id", conversation_id)) != str(conversation_id):
        raise ValueError("Event belongs to a different conversation")

    # Only explicitly supported public payloads can reach visitor channels.
    if event == "new_message":
        audience = "public"
        data = MessageResponse.model_validate(data).model_dump(mode="json")
    elif event == "conversation_status":
        audience = "public"
        data = {"conversation_id": str(conversation_id), "status": ConversationStatus(data["status"]).value}
    elif event == "conversation_activity":
        audience = "staff"
    else:
        raise ValueError("Unsupported conversation event")

    return f"chat:{audience}:{conversation_id}", data


async def publish_event(conversation_id: UUID, event: str, data: dict) -> bool:
    """Return whether Redis accepted the publish, even if no subscribers are listening."""
    channel, data = prepare_event(conversation_id, event, data)
    payload = json.dumps({
        "conversation_id": str(conversation_id),
        "event": event,
        "data": jsonable_encoder(data),
    })
    try:
        await redis_client.publish(channel, payload)
    except RedisError:
        logger.exception("Redis publish failed for %s on %s", event, channel)
        return False
    return True
