from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .models import ProcessedEvent
from loguru import logger


async def is_processed(session: AsyncSession, event_id: str) -> bool:
    """
    Check if an event has already been processed by querying the primary key.
    
    Args:
        session: Database session to use for the query
        event_id: Event ID to check (primary key)
        
    Returns:
        True if event has been processed, False otherwise
        
    Raises:
        Exception: If database query fails
    """
    try:
        result = await session.execute(
            select(ProcessedEvent).where(ProcessedEvent.event_id == event_id)
        )
        event = result.scalar_one_or_none()
        is_processed_result = event is not None
        
        if is_processed_result:
            logger.debug(f"Event {event_id} has already been processed")
        else:
            logger.debug(f"Event {event_id} has not been processed yet")
            
        return is_processed_result
    except Exception as e:
        logger.error(f"Error checking if event is processed (event_id={event_id}): {e}")
        raise


async def mark_processed(session: AsyncSession, event_id: str):
    """
    Mark an event as processed by inserting the event_id.
    
    Handles unique-key conflicts gracefully (if event is already marked,
    the function will not raise an error).
    
    Args:
        session: Database session to use for the insert
        event_id: Event ID to mark as processed (primary key)
        
    Raises:
        Exception: If database operation fails (excluding unique constraint violations)
    """
    try:
        processed_event = ProcessedEvent(event_id=event_id)
        session.add(processed_event)
        await session.commit()
        logger.info(f"Marked event as processed: {event_id}")
    except IntegrityError as e:
        # Handle unique constraint violation gracefully
        await session.rollback()
        logger.warning(f"Event {event_id} was already marked as processed (unique constraint violation)")
        # Don't re-raise - this is expected behavior for idempotency
    except Exception as e:
        logger.error(f"Error marking event as processed (event_id={event_id}): {e}")
        await session.rollback()
        raise
