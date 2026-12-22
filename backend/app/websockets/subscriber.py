import asyncio
import json
import logging
from uuid import UUID

from app.core.redis import redis_client
from app.schemas.conversation_activity import ConversationActivityResponse
from app.websockets.pubsub import prepare_event
from app.websockets.staff_activity import notify_staff
from app.websockets.websocket import broadcast

logger = logging.getLogger(__name__)
PATTERNS = ("chat:public:*", "chat:staff:*")


async def deliver_event(message: dict, recent: dict):
    try:
        body = json.loads(message["data"])
        conversation_id = UUID(str(body["conversation_id"]))
        event = body["event"]
        channel, data = prepare_event(conversation_id, event, body["data"])
        if channel != message["channel"]:
            raise ValueError("Channel mismatch")
        if event == "conversation_activity":
            activity = ConversationActivityResponse.model_validate(data)
    except (ValueError, KeyError, TypeError, RecursionError):
        logger.warning("Ignoring malformed Redis chat event")
        return

    if event == "conversation_activity":
        await notify_staff(activity)
        return

    if event == "new_message":
        # A Redis command retry can deliver the same committed row twice.
        if data["id"] in recent:
            return
        recent[data["id"]] = None
        if len(recent) > 4096:
            recent.pop(next(iter(recent)))
    await broadcast(conversation_id, {"event": event, "data": data})


async def subscribe(ready: asyncio.Event):
    """Run one listener per process. Never publish events received from Redis."""
    recent = {}
    try:
        async with redis_client.pubsub() as subscription:
            await subscription.psubscribe(*PATTERNS)
            # Wait for Redis to confirm both patterns before accepting sockets.
            for _ in PATTERNS:
                reply = await subscription.get_message(timeout=5)
                if not reply or reply["type"] != "psubscribe":
                    raise RuntimeError("Redis did not confirm chat subscription")
            ready.set()
            while True:
                try:
                    message = await subscription.get_message(timeout=None)
                except UnicodeDecodeError:
                    logger.warning("Ignoring non-UTF-8 Redis chat event")
                    continue
                if not message or message["type"] != "pmessage":
                    continue
                try:
                    await deliver_event(message, recent)
                except Exception:
                    logger.exception("Local chat delivery failed")
    except Exception:
        logger.exception("Redis chat subscriber stopped")
    finally:
        # PostgreSQL saves and direct acknowledgements remain available without Redis.
        ready.set()
