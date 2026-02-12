"""Idempotency helpers for deduplication."""
import redis.asyncio as redis
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://redis-broker:6379")
_redis_client = None


async def get_redis():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(REDIS_URL)
    return _redis_client


async def is_processed(key: str) -> bool:
    """Check if a message has been processed."""
    r = await get_redis()
    return await r.exists(f"processed:{key}") > 0


async def mark_processed(key: str, ttl: int = 86400) -> None:
    """Mark a message as processed with TTL."""
    r = await get_redis()
    await r.setex(f"processed:{key}", ttl, "1")






