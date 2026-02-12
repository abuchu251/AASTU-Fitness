"""Idempotency handling for event processing."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from loguru import logger

from app.models import ProcessedEvents


async def is_processed(session: AsyncSession, event_id: str) -> bool:
    """
    Check if an event has already been processed.
    
    Args:
        session: Async database session
        event_id: Unique event identifier
        
    Returns:
        True if event has been processed, False otherwise
    """
    try:
        result = await session.execute(
            select(ProcessedEvents).where(ProcessedEvents.event_id == event_id)
        )
        event = result.scalar_one_or_none()
        return event is not None
    except Exception as e:
        logger.error(f"Error checking if event {event_id} is processed: {e}")
        raise


async def mark_processed(session: AsyncSession, event_id: str) -> bool:
    """
    Mark an event as processed.
    
    Handles unique constraint collisions gracefully by checking if the event
    is already marked as processed before attempting to insert.
    
    Args:
        session: Async database session
        event_id: Unique event identifier
        
    Returns:
        True if event was successfully marked as processed, False if it was already processed
        
    Raises:
        Exception: If marking as processed fails for reasons other than duplicate
    """
    try:
        # Check if already processed first to avoid unnecessary insert attempt
        if await is_processed(session, event_id):
            logger.debug(f"Event {event_id} already marked as processed")
            return False
        
        # Create new processed event record
        processed_event = ProcessedEvents(event_id=event_id)
        session.add(processed_event)
        await session.flush()
        logger.info(f"Marked event {event_id} as processed")
        return True
        
    except IntegrityError as e:
        # Handle unique constraint violation gracefully
        # This can happen in race conditions where multiple workers process the same event
        await session.rollback()
        logger.warning(f"Event {event_id} was already processed (unique constraint violation)")
        # Verify it's actually in the database
        if await is_processed(session, event_id):
            logger.debug(f"Confirmed event {event_id} is already processed")
            return False
        else:
            logger.error(f"IntegrityError for {event_id} but event not found in database")
            raise
    except Exception as e:
        logger.error(f"Error marking event {event_id} as processed: {e}")
        await session.rollback()
        raise
