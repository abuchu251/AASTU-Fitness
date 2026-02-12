"""Business logic for notifications."""
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
import json

from app.models import Notification
from app.channels import CHANNELS
from app.utils import uuid4_hex


async def persist_notification(session: AsyncSession, notification: Dict[str, Any]) -> None:
    """
    Insert a new notification row into the database.
    
    Args:
        session: Async database session
        notification: Dictionary containing notification data with fields:
            - user_id: User ID
            - event_type: Type of event
            - payload: Notification payload (will be stored as JSON)
            - channel: Notification channel (e.g., "console", "email")
            
    Raises:
        Exception: If insertion fails
    """
    try:
        # Generate unique notification ID
        notification_id = uuid4_hex()
        
        # Create notification record
        notification_row = Notification(
            notification_id=notification_id,
            user_id=str(notification.get("user_id", "")),
            event_type=notification.get("event_type", "general"),
            payload=notification.get("payload", {}),
            channel=notification.get("channel", "console"),
            status="pending",
            attempts=0
        )
        
        session.add(notification_row)
        await session.flush()
        
        logger.info(
            f"Persisted notification {notification_id} for user {notification_row.user_id} "
            f"via channel {notification_row.channel}"
        )
        
    except Exception as e:
        logger.error(f"Error persisting notification: {e}")
        raise


async def send_and_update(session: AsyncSession, notification_row: Notification) -> bool:
    """
    Send notification via the appropriate channel and update status.
    
    Chooses the channel function from CHANNELS mapping, calls it with the notification
    payload, and updates the notification status based on the result.
    
    Args:
        session: Async database session
        notification_row: Notification database row to send
        
    Returns:
        True if notification was sent successfully, False otherwise
    """
    try:
        # Get channel function from dispatch mapping
        channel = notification_row.channel
        channel_func = CHANNELS.get(channel)
        
        if not channel_func:
            logger.error(f"Unknown notification channel: {channel}")
            notification_row.status = "failed"
            notification_row.attempts += 1
            notification_row.last_error = f"Unknown channel: {channel}"
            await session.flush()
            return False
        
        # Prepare notification dict for channel function
        notification_dict = {
            "notification_id": notification_row.notification_id,
            "user_id": notification_row.user_id,
            "event_type": notification_row.event_type,
            "payload": notification_row.payload if isinstance(notification_row.payload, dict) else {},
            "channel": notification_row.channel,
            "status": notification_row.status
        }
        
        # Call channel function
        logger.info(
            f"Sending notification {notification_row.notification_id} "
            f"via {channel} to user {notification_row.user_id}"
        )
        
        # For email channel, pass smtp_config if available
        smtp_config = None
        if channel == "email" and isinstance(notification_row.payload, dict):
            smtp_config = notification_row.payload.get("smtp_config")
        
        if channel == "email" and smtp_config:
            success = await channel_func(notification_dict, smtp_config)
        else:
            success = await channel_func(notification_dict)
        
        # Update notification status based on result
        notification_row.attempts += 1
        
        if success:
            notification_row.status = "sent"
            notification_row.last_error = None
            logger.info(
                f"Successfully sent notification {notification_row.notification_id} "
                f"via {channel} (attempt {notification_row.attempts})"
            )
        else:
            notification_row.status = "failed"
            notification_row.last_error = f"Channel function returned False"
            logger.warning(
                f"Failed to send notification {notification_row.notification_id} "
                f"via {channel} (attempt {notification_row.attempts})"
            )
        
        await session.flush()
        return success
        
    except Exception as e:
        logger.error(f"Error sending notification {notification_row.notification_id}: {e}")
        notification_row.status = "failed"
        notification_row.attempts += 1
        notification_row.last_error = str(e)
        await session.flush()
        return False
