"""Business logic for leaderboard and achievements."""
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, text
from loguru import logger

from app.models import Leaderboard


async def apply_achievement(session: AsyncSession, achievement: Dict[str, Any]) -> None:
    """
    Apply an achievement to the leaderboard.
    
    Upserts the leaderboard row for the user, increments their total_points,
    and recalculates ranks. Supports both global and event-scoped leaderboards.
    
    Args:
        session: Async database session
        achievement: Dictionary containing achievement data with fields:
            - achievementId: Unique achievement identifier
            - userId: User identifier (string)
            - eventId: Optional event identifier (for event-scoped leaderboards)
            - level: Achievement level
            - points: Points to add to user's total
            - reason: Reason for the achievement
            - created_at: Optional timestamp when achievement was created
            
    Raises:
        Exception: If the operation fails
    """
    user_id = str(achievement.get('userId'))
    points = int(achievement.get('points', 0))
    event_id = achievement.get('eventId')  # Optional: None = global leaderboard
    
    if not user_id or points <= 0:
        logger.warning(f"Invalid achievement data: {achievement}")
        return
    
    try:
        # Check if user exists in leaderboard for this event (or global if event_id is None)
        query = select(Leaderboard).where(Leaderboard.user_id == user_id)
        if event_id:
            query = query.where(Leaderboard.event_id == event_id)
        else:
            query = query.where(Leaderboard.event_id.is_(None))
        
        result = await session.execute(query)
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            # Update existing user: increment total_points
            existing_user.total_points += points
            logger.info(
                f"Updated user {user_id} (event: {event_id or 'global'}): "
                f"added {points} points, new total: {existing_user.total_points}"
            )
        else:
            # Insert new user
            new_user = Leaderboard(
                user_id=user_id,
                total_points=points,
                event_id=event_id,  # NULL for global, event_id for event-scoped
                rank=None  # Will be set after recalculation
            )
            session.add(new_user)
            logger.info(
                f"Created new leaderboard entry for user {user_id} "
                f"(event: {event_id or 'global'}) with {points} points"
            )
        
        await session.flush()
        
        # Recalculate ranks for this event (or global if event_id is None)
        await _recalculate_ranks(session, event_id)
        
    except Exception as e:
        logger.error(f"Error applying achievement for user {user_id}: {e}")
        raise


async def _recalculate_ranks(session: AsyncSession, event_id: Optional[str] = None) -> None:
    """
    Recalculate ranks for users in the leaderboard (event-scoped or global).
    
    Uses an efficient SQL window function approach to update ranks in a single query.
    Falls back to Python-based approach if window functions are not available.
    
    Args:
        session: Async database session
        event_id: Optional event ID to scope to specific event. None = global leaderboard
    """
    try:
        # Use SQL window function for efficient rank calculation
        # This updates all ranks in a single query, scoped to event_id
        if event_id:
            rank_update_query = text("""
                UPDATE leaderboard
                SET rank = subquery.new_rank
                FROM (
                    SELECT user_id, 
                           ROW_NUMBER() OVER (ORDER BY total_points DESC) as new_rank
                    FROM leaderboard
                    WHERE event_id = :event_id
                ) AS subquery
                WHERE leaderboard.user_id = subquery.user_id
                AND leaderboard.event_id = :event_id
            """)
            await session.execute(rank_update_query, {"event_id": event_id})
            logger.debug(f"Recalculated ranks for event {event_id} using window function")
        else:
            rank_update_query = text("""
                UPDATE leaderboard
                SET rank = subquery.new_rank
                FROM (
                    SELECT user_id, 
                           ROW_NUMBER() OVER (ORDER BY total_points DESC) as new_rank
                    FROM leaderboard
                    WHERE event_id IS NULL
                ) AS subquery
                WHERE leaderboard.user_id = subquery.user_id
                AND leaderboard.event_id IS NULL
            """)
            await session.execute(rank_update_query)
            logger.debug("Recalculated global ranks using window function")
        
    except Exception as e:
        # Fallback to Python-based approach if window function fails
        logger.warning(f"Window function approach failed, using Python fallback: {e}")
        await _recalculate_ranks_python(session, event_id)


async def _recalculate_ranks_python(session: AsyncSession, event_id: Optional[str] = None) -> None:
    """
    Recalculate ranks using Python-based approach.
    
    Fetches all users sorted by total_points and updates their ranks.
    This is a fallback method if SQL window functions are not available.
    
    Args:
        session: Async database session
        event_id: Optional event ID to scope to specific event. None = global leaderboard
    """
    # Fetch users ordered by total_points DESC, scoped to event
    query = select(Leaderboard).order_by(Leaderboard.total_points.desc())
    if event_id:
        query = query.where(Leaderboard.event_id == event_id)
    else:
        query = query.where(Leaderboard.event_id.is_(None))
    
    result = await session.execute(query)
    users = result.scalars().all()
    
    # Update ranks
    for rank, user in enumerate(users, start=1):
        user.rank = rank
    
    await session.flush()
    scope = f"event {event_id}" if event_id else "global"
    logger.debug(f"Recalculated ranks for {len(users)} users ({scope}) using Python approach")


async def get_top_n(session: AsyncSession, n: int, event_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get top N users from the leaderboard (event-scoped or global).
    
    Args:
        session: Async database session
        n: Number of top users to return
        event_id: Optional event ID to scope to specific event. None = global leaderboard
        
    Returns:
        List of dictionaries containing user_id, total_points, and rank
        Ordered by total_points DESC
    """
    query = select(Leaderboard).order_by(Leaderboard.total_points.desc()).limit(n)
    
    if event_id:
        query = query.where(Leaderboard.event_id == event_id)
    else:
        query = query.where(Leaderboard.event_id.is_(None))
    
    result = await session.execute(query)
    users = result.scalars().all()
    
    return [
        {
            "user_id": user.user_id,
            "total_points": user.total_points,
            "rank": user.rank
        }
        for user in users
    ]
