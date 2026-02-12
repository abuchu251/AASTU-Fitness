import uuid
from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Achievement
from loguru import logger


async def evaluate_for_achievements(session: AsyncSession, workout: dict) -> List[dict]:
    """
    Evaluate workout data against achievement rules and return candidate achievements.
    
    This function does NOT commit to the database. It only returns candidate achievements
    that should be persisted. The consumer will handle atomic persistence with processed_events.
    
    Args:
        session: Database session for querying existing achievements
        workout: Dictionary containing workout data with fields:
            - workoutId: str
            - userId: str
            - type: str (e.g., 'running', 'cycling')
            - duration: int (minutes)
            - distance: float (km)
            - calories: float
            - category: str ('personal' or 'challenge')
            - status: str ('approved' or 'pending')
            - recorded_at: str (ISO timestamp)
            
    Returns:
        List of candidate achievement dictionaries to be persisted
    """
    candidate_achievements = []
    
    try:
        user_id = workout.get('userId')
        if not user_id:
            logger.warning("Workout missing userId, skipping achievement evaluation")
            return candidate_achievements
        
        workout_type = workout.get('type', '').lower()
        distance = workout.get('distance', 0.0)
        category = workout.get('category', 'personal')
        status = workout.get('status', 'approved')
        
        # Determine if achievements should be provisional
        # Provisional if: challenge workout that is pending approval
        is_provisional = (category == 'challenge' and status == 'pending')
        
        logger.debug(
            f"Evaluating achievements for workout: userId={user_id}, type={workout_type}, "
            f"distance={distance}, category={category}, status={status}, provisional={is_provisional}"
        )
        
        # Rule: First 5km run
        if workout_type == 'running' and distance >= 5.0:
            achievement_type = 'first_5k'
            
            # Check if user already has this achievement (non-provisional or validated)
            has_achievement = await _has_achievement(session, user_id, achievement_type)
            
            if not has_achievement:
                achievement = {
                    "achievementId": str(uuid.uuid4()),
                    "userId": user_id,
                    "type": achievement_type,
                    "level": "silver",
                    "points": 50,
                    "reason": "Completed first 5km run",
                    "is_provisional": is_provisional
                }
                candidate_achievements.append(achievement)
                logger.info(
                    f"Generated candidate achievement: {achievement_type} for user {user_id} "
                    f"(provisional: {is_provisional})"
                )
            else:
                logger.debug(f"User {user_id} already has achievement {achievement_type}, skipping")
        
        # Award points based on workout category and status
        # Personal workouts: 1 point when completed
        # Challenge workouts: 100 points when approved
        category = workout.get('category', 'personal')
        status = workout.get('status', 'approved')
        
        if category == 'personal' and status == 'completed':
            # Personal workout completed - award 1 point
            # Check if user already has this achievement for this workout
            has_workout_achievement = await _has_workout_achievement(session, user_id, workout.get('workoutId'), 'workout_completed')
            if not has_workout_achievement:
                points_achievement = {
                    "achievementId": str(uuid.uuid4()),
                    "userId": user_id,
                    "type": "workout_completed",
                    "level": "bronze",
                    "points": 1,
                    "reason": f"Completed personal {workout_type} workout",
                    "is_provisional": False
                }
                candidate_achievements.append(points_achievement)
                logger.info(f"Awarded 1 point for personal workout completion: {workout.get('workoutId')}")
        
        elif category == 'challenge' and status == 'approved':
            # Challenge workout approved - award 100 points
            # Check if user already has this achievement for this workout
            has_challenge_achievement = await _has_workout_achievement(session, user_id, workout.get('workoutId'), 'challenge_completed')
            if not has_challenge_achievement:
                points_achievement = {
                    "achievementId": str(uuid.uuid4()),
                    "userId": user_id,
                    "type": "challenge_completed",
                    "level": "gold",
                    "points": 100,
                    "reason": f"Completed and approved challenge {workout_type} workout",
                    "is_provisional": False
                }
                candidate_achievements.append(points_achievement)
                logger.info(f"Awarded 100 points for challenge workout approval: {workout.get('workoutId')}")
        
        logger.info(
            f"Evaluated achievements for workout {workout.get('workoutId')}: "
            f"{len(candidate_achievements)} candidate(s) found"
        )
        
        return candidate_achievements
        
    except Exception as e:
        logger.error(f"Error evaluating achievements for workout: {e}")
        raise


async def _has_achievement(session: AsyncSession, user_id: str, achievement_type: str) -> bool:
    """
    Check if user already has a specific achievement type (non-provisional or validated).
    
    Args:
        session: Database session
        user_id: User ID
        achievement_type: Achievement type to check (e.g., 'first_5k')
        
    Returns:
        True if user has the achievement (non-provisional or validated), False otherwise
    """
    try:
        result = await session.execute(
            select(Achievement).where(
                Achievement.user_id == user_id,
                Achievement.type == achievement_type,
                # Only count non-provisional or validated achievements
                (Achievement.is_provisional == False) | (Achievement.validated_at.isnot(None))
            )
        )
        achievement = result.scalar_one_or_none()
        return achievement is not None
    except Exception as e:
        logger.error(f"Error checking for achievement {achievement_type} for user {user_id}: {e}")
        raise


async def _has_workout_achievement(session: AsyncSession, user_id: str, workout_id: str, achievement_type: str) -> bool:
    """
    Check if user already has a specific achievement for a specific workout.
    This prevents duplicate points for the same workout.
    
    Args:
        session: Database session
        user_id: User ID
        workout_id: Workout ID to check
        achievement_type: Achievement type to check (e.g., 'workout_completed')
        
    Returns:
        True if user already has this achievement for this workout, False otherwise
    """
    try:
        # For workout-based achievements, we check by reason which contains workout info
        # This is a simple approach - in production you might want a workout_id field in achievements
        result = await session.execute(
            select(Achievement).where(
                Achievement.user_id == user_id,
                Achievement.type == achievement_type
            )
        )
        achievements = result.scalars().all()
        # Check if any achievement reason mentions this workout_id
        for achievement in achievements:
            if workout_id and workout_id in (achievement.reason or ""):
                return True
        return False
    except Exception as e:
        logger.error(f"Error checking for workout achievement {achievement_type} for user {user_id}, workout {workout_id}: {e}")
        return False  # Return False on error to allow achievement creation


async def _has_achievement(session: AsyncSession, user_id: str, achievement_type: str) -> bool:
    """
    Check if user already has a specific achievement type (non-provisional or validated).
    
    Args:
        session: Database session
        user_id: User ID
        achievement_type: Achievement type to check (e.g., 'first_5k')
        
    Returns:
        True if user has the achievement (non-provisional or validated), False otherwise
    """
    try:
        result = await session.execute(
            select(Achievement).where(
                Achievement.user_id == user_id,
                Achievement.type == achievement_type,
                # Only count non-provisional or validated achievements
                (Achievement.is_provisional == False) | (Achievement.validated_at.isnot(None))
            )
        )
        achievement = result.scalar_one_or_none()
        return achievement is not None
    except Exception as e:
        logger.error(f"Error checking for achievement {achievement_type} for user {user_id}: {e}")
        raise