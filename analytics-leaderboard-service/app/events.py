"""Event publishing utilities for Redis streams."""
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any
import redis.asyncio as redis
from loguru import logger


def now_iso() -> str:
    """
    Get current timestamp in ISO 8601 format.
    
    Returns:
        ISO 8601 formatted timestamp string
    """
    return datetime.now(timezone.utc).isoformat()


async def publish_leaderboard_event(redis_url: str, payload: Dict[str, Any]) -> str:
    """
    Publish a leaderboard update event to Redis stream.
    
    Creates an event with unique ID, type, timestamp, and payload data,
    then publishes it to the "leaderboard" Redis stream.
    
    Args:
        redis_url: Redis connection URL (e.g., "redis://redis:6379/0")
        payload: Event payload data to include in the event
        
    Returns:
        The generated eventId (UUID string)
        
    Raises:
        Exception: If publishing to Redis fails
    """
    # Generate event ID
    event_id = str(uuid.uuid4())
    
    # Build event structure
    event = {
        "eventId": event_id,
        "eventType": "leaderboard.updated",
        "timestamp": now_iso(),
        "data": payload
    }
    
    # Connect to Redis and publish
    redis_client = None
    try:
        redis_client = await redis.from_url(redis_url, decode_responses=False)
        
        # XADD to stream "leaderboard" with field "payload" containing JSON
        stream_name = "leaderboard"
        event_json = json.dumps(event)
        
        # XADD stream_name * payload event_json
        message_id = await redis_client.xadd(
            stream_name,
            {"payload": event_json}
        )
        
        logger.info(f"Published leaderboard event {event_id} to stream {stream_name} (message_id: {message_id})")
        return event_id
        
    except Exception as e:
        logger.error(f"Failed to publish leaderboard event {event_id}: {e}")
        raise
    finally:
        if redis_client:
            await redis_client.aclose()
