"""Event definitions and publishing utilities."""
import json
import uuid
from typing import Dict, Any
import redis.asyncio as redis
from loguru import logger

from app.utils import now_iso


async def publish_notification_event(redis_url: str, payload: Dict[str, Any]) -> str:
    """
    Publish a notification.created event to Redis stream.
    
    Creates an event with unique ID, type, timestamp, and payload data,
    then publishes it to the "notifications" Redis stream.
    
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
        "eventType": "notification.created",
        "timestamp": now_iso(),
        "data": payload
    }
    
    # Connect to Redis and publish
    redis_client = None
    try:
        redis_client = await redis.from_url(redis_url, decode_responses=False)
        
        # XADD to stream "notifications" with field "payload" containing JSON
        stream_name = "notifications"
        event_json = json.dumps(event)
        
        # XADD stream_name * payload event_json
        message_id = await redis_client.xadd(
            stream_name,
            {"payload": event_json}
        )
        
        logger.info(f"Published notification event {event_id} to stream {stream_name} (message_id: {message_id})")
        return event_id
        
    except Exception as e:
        logger.error(f"Failed to publish notification event {event_id}: {e}")
        raise
    finally:
        if redis_client:
            await redis_client.aclose()
