from redis.asyncio import Redis

from app.core.config import settings


redis_client = Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    max_connections=50,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30
)


async def get_redis():
    return redis_client