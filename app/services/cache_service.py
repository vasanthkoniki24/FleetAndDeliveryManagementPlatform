import json
from typing import Any
from redis.asyncio import Redis


class CacheService:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def set(self, key: str, value: str, ttl: int | None = None) -> None:
        if ttl:
            await self._redis.setex(key, ttl, value)
        else:
            await self._redis.set(key, value)

    async def get(self, key: str) -> str | None:
        value = await self._redis.get(key)
        return value

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def exists(self, key: str) -> bool:
        result = await self._redis.exists(key)
        return bool(result)

    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        serialized = json.dumps(value, default=str)
        await self.set(key, serialized, ttl)

    async def get_json(self, key: str) -> Any | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None

    async def increment(self, key: str) -> int:
        return await self._redis.incr(key)

    async def expire(self, key: str, ttl: int) -> None:
        await self._redis.expire(key, ttl)
