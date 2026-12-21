from uuid import UUID

from app.core.redis import redis_client
from app.schemas.presence import PresenceStatus


async def set_agent_presence(user_id: UUID, status: PresenceStatus) -> PresenceStatus:

    key = f"agent:presence:{user_id}"

    await redis_client.set(key, status.value)

    return status


async def get_agent_presence(user_id: UUID) -> PresenceStatus:

    key = f"agent:presence:{user_id}"

    status = await redis_client.get(key)

    if status is None:
        return PresenceStatus.OFFLINE

    return PresenceStatus(status)
