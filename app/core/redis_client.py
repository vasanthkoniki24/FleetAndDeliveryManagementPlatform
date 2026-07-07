import redis.asyncio as aioredis
from redis.asyncio import Redis, ConnectionPool
from typing import Optional
from app.core.config import settings

_pool: Optional[ConnectionPool] = None


def get_connection_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=20,
            decode_responses=True,
        )
    return _pool


async def get_redis_client() -> Redis:
    pool = get_connection_pool()
    return aioredis.Redis(connection_pool=pool)


async def get_redis() -> Redis:
    return await get_redis_client()


async def close_redis_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.disconnect()
        _pool = None
