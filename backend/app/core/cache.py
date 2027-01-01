"""Redis caching layer for computed results."""

import json
from typing import Any

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_redis = None


async def get_redis():
    """Get or create a Redis connection."""
    global _redis
    if _redis is None:
        try:
            import redis.asyncio as aioredis

            _redis = aioredis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=3,
            )
            await _redis.ping()
            logger.info("Redis connected: %s", settings.redis_url)
        except Exception as e:
            logger.warning("Redis unavailable (caching disabled): %s", e)
            _redis = None
    return _redis


async def cache_get(key: str) -> Any | None:
    """Get a cached value by key."""
    r = await get_redis()
    if r is None:
        return None
    try:
        value = await r.get(f"vidsynth:{key}")
        if value:
            return json.loads(value)
    except Exception as e:
        logger.debug("Cache get error: %s", e)
    return None


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    """Set a cached value with optional TTL."""
    r = await get_redis()
    if r is None:
        return
    try:
        serialized = json.dumps(value)
        await r.set(
            f"vidsynth:{key}",
            serialized,
            ex=ttl or settings.cache_ttl_seconds,
        )
    except Exception as e:
        logger.debug("Cache set error: %s", e)


async def cache_delete(key: str) -> None:
    """Delete a cached value."""
    r = await get_redis()
    if r is None:
        return
    try:
        await r.delete(f"vidsynth:{key}")
    except Exception:
        pass


async def cache_close() -> None:
    """Close the Redis connection."""
    global _redis
    if _redis:
        try:
            await _redis.close()
        except Exception:
            pass
        _redis = None
