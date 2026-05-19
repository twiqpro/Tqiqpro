from __future__ import annotations

import json
import logging
from typing import Any, Optional

import redis.asyncio as redis

from app.config import get_settings

logger = logging.getLogger(__name__)

_redis: Optional[redis.Redis] = None


async def get_redis() -> Optional[redis.Redis]:
    global _redis
    if _redis is not None:
        return _redis
    try:
        client = redis.from_url(
            get_settings().redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        await client.ping()
        _redis = client
        return _redis
    except Exception as exc:
        logger.warning("Redis unavailable, caching disabled: %s", exc)
        return None


class RedisCache:
    async def get(self, key: str) -> Optional[Any]:
        client = await get_redis()
        if not client:
            return None
        try:
            raw = await client.get(key)
            if raw is None:
                logger.debug("cache miss: %s", key)
                return None
            logger.debug("cache hit: %s", key)
            return json.loads(raw)
        except Exception as exc:
            logger.warning("Redis get failed for %s: %s", key, exc)
            return None

    async def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        client = await get_redis()
        if not client:
            return
        try:
            await client.set(key, json.dumps(value), ex=ttl)
        except Exception as exc:
            logger.warning("Redis set failed for %s: %s", key, exc)

    async def delete(self, key: str) -> None:
        client = await get_redis()
        if not client:
            return
        try:
            await client.delete(key)
        except Exception as exc:
            logger.warning("Redis delete failed for %s: %s", key, exc)
