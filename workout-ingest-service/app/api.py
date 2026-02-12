import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_session
from .models import Workout, Event, EventParticipant, Team
from .events import publish_workout_event
from .auth_middleware import require_hr_admin, get_current_user_id
from sqlalchemy import select
from typing import List, Optional
from loguru import logger

router = APIRouter()


# Legacy request model (for backward compatibility)
class WorkoutRequest(BaseModel):
    userId: str
    type: str
    duration: int
    distance: float
    calories: float
    eventId: Optional[str] = None
    category: Optional[str] = 'personal'

# New request models for workout planning workflow
class CreateWorkoutRequest(BaseModel):
    type: str  # Workout type (running, cycling, etc.)
    target_distance: Optional[float] = None  # Target distance in km
    target_duration: Optional[int] = None  # Target duration in minutes
    target_calories: Optional[float] = None  # Target calories
    target_date: Optional[datetime] = None  # When user plans to do it
    notes: Optional[str] = None  # Workout description/notes
    eventId: Optional[str] = None  # Optional: Link to event/challenge
    category: Optional[str] = 'personal'  # 'personal' or 'challenge'


class UpdateProgressRequest(BaseModel):
    current_distance: Optional[float] = None  # Current distance covered
    current_calories: Optional[float] = None  # Current calories burned
    notes: Optional[str] = None  # Progress notes


async def _check_auto_approval_rules(
    session: AsyncSession,
    user_id: str,
    workout_request: WorkoutRequest,
    event: Event
) -> bool:
    """
    Check if workout meets auto-approval rules.
    
    Rules:
    - Check daily limits (distance, calories)
    - Check evidence requirements (future: photo/evidence)
    - Check suspicious patterns (future: pattern detection)
    
    Returns:
        True if workout should be auto-approved, False otherwise
    """
    if not event.rules or not isinstance(event.rules, dict):
        return False
    
    thresholds = event.rules.get('auto_approval_thresholds', {})
    if not thresholds:
        return False
    
    # Check daily limits
    today = datetime.utcnow().date()
    stmt = select(Workout).where(
        Workout.user_id == user_id,
        Workout.event_id == event.event_id,
        Workout.status == 'approved',
        func.date(Workout.created_at) == today
    )
    result = await session.execute(stmt)
    today_workouts = result.scalars().all()
    
    total_distance = sum(w.distance for w in today_workouts) + workout_request.distance
    total_calories = sum(w.calories for w in today_workouts) + workout_request.calories
    
    max_distance = thresholds.get('max_distance_per_day', 100.0)
    max_calories = thresholds.get('max_calories_per_day', 10000)
    
    if total_distance > max_distance or total_calories > max_calories:
        logger.warning(
            f"Auto-approval failed: exceeds daily limits for user {user_id} "
            f"(distance: {total_distance}/{max_distance}, calories: {total_calories}/{max_calories})"
        )
        return False
    
    # Additional checks: evidence requirements (future implementation)
    # require_evidence = thresholds.get('require_evidence', False)
    # if require_evidence and not workout_request.evidence:
    #     return False
    
    logger.info(f"Auto-approval rules passed for user {user_id}")
    return True


@router.post("/workouts/submit")
async def submit_workout(
    workout_request: WorkoutRequest,
    current_user_id: Optional[str] = Depends(get_current_user_id),  # Optional auth for backward compatibility
    session: AsyncSession = Depends(get_session)
):
    """
    Submit a workout record.
    
    Logic:
    - If category='personal': Auto-approve, publish event immediately
    - If category='challenge': Check auto-approval rules, then either:
      - Auto-approve if rules pass
      - Mark as pending for HR review
    
    Returns:
        Response with status ('approved' or 'pending') and workoutId
    """
    try:
        # Generate workoutId
        workout_id = str(uuid.uuid4())
        
        # Use authenticated user_id if available, otherwise use request userId
        user_id = current_user_id if current_user_id else workout_request.userId
        
        # Determine category (default to 'personal' for backward compatibility)
        category = workout_request.category or 'personal'
        
        # Validate category
        if category not in ['personal', 'challenge']:
            raise HTTPException(
                status_code=400,
                detail="Category must be 'personal' or 'challenge'"
            )
        
        # If challenge workout, check if event exists and has auto-approval
        should_auto_approve = False
        if category == 'challenge' and workout_request.eventId:
            event = await session.get(Event, workout_request.eventId)
            if not event:
                raise HTTPException(
                    status_code=404,
                    detail=f"Event {workout_request.eventId} not found"
                )
            
            if event.auto_approval_enabled:
                should_auto_approve = await _check_auto_approval_rules(
                    session, user_id, workout_request, event
                )
        
        # Determine initial status
        if category == 'personal' or should_auto_approve:
            status = 'approved'
            approved_by = 'system'  # System auto-approval
            approved_at = datetime.utcnow()
        else:
            status = 'pending'
            approved_by = None
            approved_at = None
        
        # Create workout record
        workout = Workout(
            workout_id=workout_id,
            user_id=user_id,
            event_id=workout_request.eventId,
            type=workout_request.type,
            duration=workout_request.duration,
            distance=workout_request.distance,
            calories=workout_request.calories,
            category=category,
            status=status,
            approved_by=approved_by,
            approved_at=approved_at
        )
        
        # Store workout in DB
        session.add(workout)
        await session.commit()
        await session.refresh(workout)
        
        logger.info(
            f"Workout submitted: {workout_id} (user: {user_id}, category: {category}, status: {status})"
        )
        
        # If approved (personal or auto-approved), publish event immediately
        if status == 'approved':
            workout_data = {
                "workoutId": workout.workout_id,
                "userId": workout.user_id,
                "eventId": workout.event_id,
                "type": workout.type,
                "duration": workout.duration,
                "distance": workout.distance,
                "calories": workout.calories,
                "category": workout.category,
                "status": workout.status
            }
            try:
                event_id = await publish_workout_event(workout_data)
                logger.info(f"Workout {workout_id} auto-approved and event published: {event_id}")
            except Exception as e:
                logger.error(f"Failed to publish workout event after auto-approval: {e}")
                # Don't fail the submission if event publishing fails
                # The workout is already approved in the database
        
        return {
            "status": status,
            "workoutId": workout_id,
            "message": (
                "Workout submitted and approved" if status == 'approved'
                else "Workout submitted - pending HR approval"
            )
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing workout submission: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process workout: {str(e)}")


@router.post("/workouts/create")
async def create_workout(
    workout_request: CreateWorkoutRequest,
    current_user_id: Optional[str] = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new workout plan.
    
    Creates a workout with status='planned'. User can then update progress
    and finish it later.
    
    Returns:
        Created workout with workoutId
    """
    try:
        if not current_user_id:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        workout_id = str(uuid.uuid4())
        category = workout_request.category or 'personal'
        
        # Create planned workout
        workout = Workout(
            workout_id=workout_id,
            user_id=current_user_id,
            type=workout_request.type,
            target_distance=workout_request.target_distance,
            target_duration=workout_request.target_duration,
            target_calories=workout_request.target_calories,
            target_date=workout_request.target_date,
            notes=workout_request.notes,
            event_id=workout_request.eventId,
            category=category,
            status='planned'  # Start as planned
        )
        
        session.add(workout)
        await session.commit()
        await session.refresh(workout)
        
        logger.info(f"Workout created: {workout_id} (user: {current_user_id}, type: {workout_request.type})")
        
        # Publish workout.created event for notifications
        try:
            import json
            from datetime import datetime, timezone
            from redis.asyncio import Redis
            import os
            
            event_id = str(uuid.uuid4())
            timestamp = datetime.now(timezone.utc).isoformat()
            
            workout_data = {
                "workoutId": workout.workout_id,
                "userId": workout.user_id,
                "eventId": workout.event_id,
                "type": workout.type,
                "status": workout.status,
                "category": workout.category,
                "target_distance": workout.target_distance,
                "target_duration": workout.target_duration,
                "target_calories": workout.target_calories,
                "message": f"Your {workout.type} workout plan has been created! Start tracking your progress.",
                "title": "Workout Created"
            }
            
            # Create event with specific type for workout creation
            event = {
                "eventId": event_id,
                "eventType": "workout.created",  # Specific event type for creation
                "timestamp": timestamp,
                "data": workout_data
            }
            
            payload = json.dumps(event)
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis_client = Redis.from_url(redis_url, decode_responses=False)
            # Wait for event to be published to Redis (ensures it's in the stream)
            await redis_client.xadd("workouts", {"payload": payload})
            await redis_client.aclose()
            
            logger.info(f"Workout creation event published: {event_id} (eventType: workout.created)")
        except Exception as e:
            logger.error(f"Failed to publish workout creation event: {e}")
            # Don't fail the creation if event publishing fails
        
        return {
            "workoutId": workout_id,
            "status": "planned",
            "message": "Workout created successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating workout: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create workout: {str(e)}")


@router.post("/workouts/{workout_id}/update-progress")
async def update_workout_progress(
    workout_id: str = Path(..., description="Workout ID"),
    progress_request: UpdateProgressRequest = ...,
    current_user_id: Optional[str] = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Update workout progress.
    
    Updates current distance/calories and sets status to 'in_progress'
    if not already in progress.
    
    Returns:
        Updated workout
    """
    try:
        if not current_user_id:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        workout = await session.get(Workout, workout_id)
        
        if not workout:
            raise HTTPException(status_code=404, detail=f"Workout {workout_id} not found")
        
        # Verify ownership
        if workout.user_id != current_user_id:
            raise HTTPException(status_code=403, detail="You can only update your own workouts")
        
        # Update progress fields
        if progress_request.current_distance is not None:
            workout.current_distance = progress_request.current_distance
        if progress_request.current_calories is not None:
            workout.current_calories = progress_request.current_calories
        if progress_request.notes is not None:
            workout.notes = progress_request.notes
        
        # Set status to in_progress if it's still planned
        if workout.status == 'planned':
            workout.status = 'in_progress'
        
        await session.commit()
        await session.refresh(workout)
        
        logger.info(f"Workout progress updated: {workout_id}")
        
        return {
            "workoutId": workout_id,
            "status": workout.status,
            "message": "Progress updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating workout progress: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update progress: {str(e)}")


@router.post("/workouts/{workout_id}/finish")
async def finish_workout(
    workout_id: str = Path(..., description="Workout ID"),
    current_user_id: Optional[str] = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Finish a workout.
    
    Marks workout as completed. Uses current_distance/current_calories
    as final values, or target values if current not set.
    
    Returns:
        Completed workout
    """
    try:
        if not current_user_id:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        workout = await session.get(Workout, workout_id)
        
        if not workout:
            raise HTTPException(status_code=404, detail=f"Workout {workout_id} not found")
        
        # Verify ownership
        if workout.user_id != current_user_id:
            raise HTTPException(status_code=403, detail="You can only finish your own workouts")
        
        # Check if already completed
        if workout.status == 'completed':
            raise HTTPException(status_code=400, detail="Workout is already completed")
        
        # Set final values from current progress, or use target if current not set
        workout.distance = workout.current_distance if workout.current_distance is not None else workout.target_distance
        workout.calories = workout.current_calories if workout.current_calories is not None else workout.target_calories
        
        # Calculate duration if we have distance and type (rough estimate)
        # This is a simple heuristic - can be improved
        if workout.duration is None and workout.distance is not None:
            # Rough estimate: 10 km/h for running, 20 km/h for cycling
            speed_kmh = 10.0 if workout.type.lower() == 'running' else 20.0
            workout.duration = int((workout.distance / speed_kmh) * 60) if workout.distance > 0 else None
        
        # Set status based on category:
        # - Personal workouts: 'completed' (auto-approved, award points immediately)
        # - Challenge workouts: 'pending' (requires HR approval, award points after approval)
        if workout.category == 'challenge':
            workout.status = 'pending'
            logger.info(f"Challenge workout {workout_id} submitted - pending HR approval")
        else:
            workout.status = 'completed'
            logger.info(f"Personal workout {workout_id} completed")
        
        await session.commit()
        await session.refresh(workout)
        
        logger.info(f"Workout finished: {workout_id}")
        
        # Publish workout.finished event for notifications
        try:
            import json
            from datetime import datetime, timezone
            from redis.asyncio import Redis
            import os
            
            event_id = str(uuid.uuid4())
            timestamp = datetime.now(timezone.utc).isoformat()
            
            workout_data = {
                "workoutId": workout.workout_id,
                "userId": workout.user_id,
                "eventId": workout.event_id,
                "type": workout.type,
                "duration": workout.duration,
                "distance": workout.distance,
                "calories": workout.calories,
                "category": workout.category,
                "status": workout.status,
                "message": f"Congratulations! You've completed your {workout.type} workout.",
                "title": "Workout Completed!"
            }
            
            event = {
                "eventId": event_id,
                "eventType": "workout.finished",
                "timestamp": timestamp,
                "data": workout_data
            }
            
            payload = json.dumps(event)
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis_client = Redis.from_url(redis_url, decode_responses=False)
            await redis_client.xadd("workouts", {"payload": payload})
            await redis_client.aclose()
            
            logger.info(f"Workout finished notification event published: {event_id}")
        except Exception as e:
            logger.error(f"Failed to publish workout finished notification event: {e}")
        
        # Publish workout event for achievements/leaderboard
        # Only publish for personal workouts (completed status)
        # Challenge workouts will be published when approved by HR
        if workout.category == 'personal' and workout.status == 'completed':
            workout_data = {
                "workoutId": workout.workout_id,
                "userId": workout.user_id,
                "eventId": workout.event_id,
                "type": workout.type,
                "duration": workout.duration,
                "distance": workout.distance,
                "calories": workout.calories,
                "category": workout.category,
                "status": workout.status
            }
            try:
                event_id = await publish_workout_event(workout_data)
                logger.info(f"Personal workout completion event published: {event_id}")
            except Exception as e:
                logger.error(f"Failed to publish workout completion event: {e}")
        elif workout.category == 'challenge':
            logger.info(f"Challenge workout {workout_id} submitted - will publish achievement event after HR approval")
            return {
                "workoutId": workout_id,
                "status": "pending",
                "message": "Challenge workout submitted - pending HR approval"
            }
        else:
            return {
                "workoutId": workout_id,
                "status": "completed",
                "message": "Workout completed successfully"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finishing workout: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to finish workout: {str(e)}")


class WorkoutResponse(BaseModel):
    workout_id: str
    user_id: str
    type: str
    # Final/completed values
    duration: Optional[int] = None
    distance: Optional[float] = None
    calories: Optional[float] = None
    # Target/goal fields
    target_distance: Optional[float] = None
    target_duration: Optional[int] = None
    target_calories: Optional[float] = None
    target_date: Optional[str] = None
    # Progress tracking
    current_distance: Optional[float] = None
    current_calories: Optional[float] = None
    # Notes
    notes: Optional[str] = None
    created_at: str
    status: Optional[str] = None
    category: Optional[str] = None
    event_id: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    rejection_reason: Optional[str] = None

    class Config:
        from_attributes = True


@router.get("/workouts", response_model=List[WorkoutResponse])
async def get_workouts(
    userId: Optional[str] = None,
    status: Optional[str] = None,  # Filter by status: 'planned', 'in_progress', 'completed'
    limit: int = 50,
    current_user_id: Optional[str] = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Get list of workouts.
    
    If userId is not provided and user is authenticated, returns only current user's workouts.
    If userId is provided, returns that user's workouts (if current user has permission).
    
    Args:
        userId: Optional filter by user ID
        status: Optional filter by status ('planned', 'in_progress', 'completed')
        limit: Maximum number of workouts to return (default: 50, max: 100)
        session: Database session
        
    Returns:
        List of workouts ordered by created_at DESC
    """
    try:
        limit = min(limit, 100)  # Cap at 100
        
        query = select(Workout)
        
        # Default to current user's workouts if authenticated and no userId specified
        if userId:
            query = query.where(Workout.user_id == userId)
        elif current_user_id:
            query = query.where(Workout.user_id == current_user_id)
        
        # Filter by status if provided
        # For history view, we want to show completed, approved, rejected, and pending
        if status:
            if status == 'all' or status == 'history':
                # Show all statuses for history view
                query = query.where(
                    Workout.status.in_(['completed', 'approved', 'rejected', 'pending'])
                )
            else:
                query = query.where(Workout.status == status)
        
        query = query.order_by(Workout.created_at.desc()).limit(limit)
        
        result = await session.execute(query)
        workouts = result.scalars().all()
        
        return [
            WorkoutResponse(
                workout_id=w.workout_id,
                user_id=w.user_id,
                type=w.type,
                duration=w.duration,
                distance=w.distance,
                calories=w.calories,
                target_distance=w.target_distance,
                target_duration=w.target_duration,
                target_calories=w.target_calories,
                target_date=w.target_date.isoformat() if w.target_date else None,
                current_distance=w.current_distance,
                current_calories=w.current_calories,
                notes=w.notes,
                created_at=w.created_at.isoformat() if w.created_at else "",
                status=w.status,
                category=w.category,
                event_id=w.event_id,
                approved_by=w.approved_by,
                approved_at=w.approved_at.isoformat() if w.approved_at else None,
                rejection_reason=w.rejection_reason
            )
            for w in workouts
        ]
    except Exception as e:
        logger.error(f"Error fetching workouts: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch workouts: {str(e)}")


@router.get("/workouts/pending", response_model=List[WorkoutResponse])
async def get_pending_workouts(
    limit: int = 50,
    current_user: dict = Depends(require_hr_admin),  # Require HR admin
    session: AsyncSession = Depends(get_session)
):
    """
    HR endpoint to get all pending workouts awaiting approval.
    
    Args:
        limit: Maximum number of workouts to return (default: 50, max: 100)
        session: Database session
        
    Returns:
        List of pending workouts ordered by created_at DESC (oldest first for HR review)
    """
    try:
        limit = min(limit, 100)  # Cap at 100
        
        query = select(Workout).where(
            Workout.status == 'pending'
        ).order_by(Workout.created_at.asc()).limit(limit)  # Oldest first for HR
        
        result = await session.execute(query)
        workouts = result.scalars().all()
        
        logger.info(f"Retrieved {len(workouts)} pending workouts for HR review")
        
        return [
            WorkoutResponse(
                workout_id=w.workout_id,
                user_id=w.user_id,
                type=w.type,
                duration=w.duration,
                distance=w.distance,
                calories=w.calories,
                created_at=w.created_at.isoformat() if w.created_at else "",
                status=w.status,
                category=w.category,
                event_id=w.event_id,
                approved_by=w.approved_by,
                approved_at=w.approved_at.isoformat() if w.approved_at else None,
                rejection_reason=w.rejection_reason
            )
            for w in workouts
        ]
    except Exception as e:
        logger.error(f"Error fetching pending workouts: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch pending workouts: {str(e)}")


class ApprovalRequest(BaseModel):
    # approved_by is now extracted from JWT token, but keeping for backward compatibility
    approved_by: Optional[str] = None  # Optional, will use authenticated user if not provided


class RejectionRequest(BaseModel):
    rejected_by: str  # HR admin user_id
    rejection_reason: str  # Reason for rejection


@router.post("/workouts/{workout_id}/approve")
async def approve_workout(
    workout_id: str = Path(..., description="Workout ID to approve"),
    approval_request: ApprovalRequest = ...,
    current_user: dict = Depends(require_hr_admin),  # Require HR admin
    session: AsyncSession = Depends(get_session)
):
    """
    HR endpoint to approve a pending workout.
    
    When approved:
    1. Updates workout status to 'approved'
    2. Records who approved and when
    3. Publishes workout.recorded event (triggers achievement engine)
    4. Achievement engine processes and updates leaderboard
    
    Args:
        workout_id: The workout ID to approve
        approval_request: Contains approved_by (HR admin user_id)
        
    Returns:
        Success response with workout details
    """
    try:
        # Get workout from database
        workout = await session.get(Workout, workout_id)
        
        if not workout:
            raise HTTPException(status_code=404, detail=f"Workout {workout_id} not found")
        
        if workout.status != 'pending':
            raise HTTPException(
                status_code=400, 
                detail=f"Workout {workout_id} is already {workout.status}. Only pending workouts can be approved."
            )
        
        # Update workout status
        workout.status = 'approved'
        workout.approved_by = current_user["user_id"]  # Use authenticated user ID
        workout.approved_at = datetime.utcnow()
        
        await session.commit()
        await session.refresh(workout)
        
        logger.info(f"Workout {workout_id} approved by {approval_request.approved_by}")
        
        # NOW publish the workout event (triggers achievement engine, leaderboard, notifications)
        workout_data = {
            "workoutId": workout.workout_id,
            "userId": workout.user_id,
            "eventId": workout.event_id,  # Include event_id if present
            "type": workout.type,
            "duration": workout.duration,
            "distance": workout.distance,
            "calories": workout.calories,
            "category": workout.category,
            "status": workout.status
        }
        
        try:
            event_id = await publish_workout_event(workout_data)
            logger.info(f"Workout event published after approval: {event_id} (category: {workout.category}, will award points)")
        except Exception as e:
            logger.error(f"Failed to publish workout event after approval: {e}")
            # Don't fail the approval if event publishing fails
            # The workout is already approved in the database
        
        return {
            "status": "approved",
            "workoutId": workout_id,
            "message": f"Workout approved successfully by {current_user['user_id']}",
            "approved_by": current_user["user_id"],
            "approved_at": workout.approved_at.isoformat() if workout.approved_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving workout {workout_id}: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to approve workout: {str(e)}")


@router.post("/workouts/{workout_id}/reject")
async def reject_workout(
    workout_id: str = Path(..., description="Workout ID to reject"),
    rejection_request: RejectionRequest = ...,
    current_user: dict = Depends(require_hr_admin),  # Require HR admin
    session: AsyncSession = Depends(get_session)
):
    """
    HR endpoint to reject a pending workout.
    
    When rejected:
    1. Updates workout status to 'rejected'
    2. Records rejection reason and who rejected
    3. Does NOT publish event (workout is not processed)
    4. Employee can see rejection reason
    
    Args:
        workout_id: The workout ID to reject
        rejection_request: Contains rejected_by and rejection_reason
        
    Returns:
        Success response with workout details
    """
    try:
        # Get workout from database
        workout = await session.get(Workout, workout_id)
        
        if not workout:
            raise HTTPException(status_code=404, detail=f"Workout {workout_id} not found")
        
        if workout.status != 'pending':
            raise HTTPException(
                status_code=400, 
                detail=f"Workout {workout_id} is already {workout.status}. Only pending workouts can be rejected."
            )
        
        # Update workout status
        workout.status = 'rejected'
        workout.rejection_reason = rejection_request.rejection_reason
        # Note: We could add rejected_by and rejected_at fields if needed
        
        await session.commit()
        await session.refresh(workout)
        
        logger.info(f"Workout {workout_id} rejected by {rejection_request.rejected_by}. Reason: {rejection_request.rejection_reason}")
        
        # Do NOT publish event - rejected workouts don't trigger achievements/leaderboard
        
        return {
            "status": "rejected",
            "workoutId": workout_id,
            "message": f"Workout rejected by {rejection_request.rejected_by}",
            "rejection_reason": rejection_request.rejection_reason
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rejecting workout {workout_id}: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to reject workout: {str(e)}")


# ==================== EVENT MANAGEMENT ENDPOINTS ====================

class EventCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    # created_by is now extracted from JWT token
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    type: str = 'individual'  # 'individual', 'team', 'both'
    event_category: str = 'challenge'  # 'event' (competition) or 'challenge' (company challenge)
    rules: Optional[dict] = None
    auto_approval_enabled: Optional[bool] = False  # Enable auto-approval for qualifying workouts


class EventUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = None  # 'draft', 'active', 'completed', 'cancelled'
    type: Optional[str] = None
    rules: Optional[dict] = None
    auto_approval_enabled: Optional[bool] = None  # Enable auto-approval for qualifying workouts


class EventResponse(BaseModel):
    event_id: str
    name: str
    description: Optional[str]
    created_by: Optional[str]
    start_date: Optional[str]
    end_date: Optional[str]
    status: str
    type: str
    event_category: Optional[str] = 'challenge'  # 'event' (competition) or 'challenge' (company challenge)
    rules: Optional[dict]
    auto_approval_enabled: Optional[bool] = False
    created_at: str
    participant_count: Optional[int] = None

    class Config:
        from_attributes = True


class JoinEventRequest(BaseModel):
    user_id: str
    team_id: Optional[str] = None  # Optional, for team events


@router.post("/events", response_model=EventResponse)
async def create_event(
    event_request: EventCreateRequest,
    current_user: dict = Depends(require_hr_admin),  # Require HR admin
    session: AsyncSession = Depends(get_session)
):
    """
    HR endpoint to create a new fitness event/challenge.
    
    Args:
        event_request: Event creation data
        
    Returns:
        Created event details
    """
    try:
        event_id = str(uuid.uuid4())
        
        # Determine status based on event category
        # Events (competitions) can be draft or active, challenges are active immediately
        initial_status = 'active' if event_request.event_category == 'challenge' else 'draft'
        
        event = Event(
            event_id=event_id,
            name=event_request.name,
            description=event_request.description,
            created_by=current_user["user_id"],  # Use authenticated user ID
            start_date=event_request.start_date,
            end_date=event_request.end_date,
            type=event_request.type,
            event_category=event_request.event_category,  # 'event' or 'challenge'
            rules=event_request.rules,
            auto_approval_enabled=event_request.auto_approval_enabled or False,
            status=initial_status
        )
        
        session.add(event)
        await session.commit()
        await session.refresh(event)
        
        logger.info(f"{'Event' if event_request.event_category == 'event' else 'Challenge'} created: {event_id} by {current_user['user_id']}")
        
        # Send notification to creator (only for challenges)
        if event_request.event_category == 'challenge':
            try:
                import json
                from datetime import datetime, timezone
                from redis.asyncio import Redis
                import os
                
                notification_event_id = str(uuid.uuid4())
                timestamp = datetime.now(timezone.utc).isoformat()
                
                notification_data = {
                    "userId": current_user["user_id"],
                    "eventId": event_id,
                    "eventName": event.name,
                    "message": f"Company challenge '{event.name}' created successfully!",
                    "title": "Challenge Created"
                }
                
                notification_event = {
                    "eventId": notification_event_id,
                    "eventType": "challenge.created",
                    "timestamp": timestamp,
                    "data": notification_data
                }
                
                payload = json.dumps(notification_event)
                redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
                redis_client = Redis.from_url(redis_url, decode_responses=False)
                await redis_client.xadd("workouts", {"payload": payload})
                await redis_client.aclose()
                
                logger.info(f"Challenge creation notification published: {notification_event_id}")
            except Exception as e:
                logger.error(f"Failed to publish challenge creation notification: {e}")
        
        return EventResponse(
            event_id=event.event_id,
            name=event.name,
            description=event.description,
            created_by=event.created_by,
            start_date=event.start_date.isoformat() if event.start_date else None,
            end_date=event.end_date.isoformat() if event.end_date else None,
            status=event.status,
            type=event.type,
            event_category=getattr(event, 'event_category', 'challenge'),
            rules=event.rules,
            auto_approval_enabled=event.auto_approval_enabled,
            created_at=event.created_at.isoformat() if event.created_at else "",
            participant_count=0
        )
        
    except Exception as e:
        logger.error(f"Error creating event: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create event: {str(e)}")


@router.get("/events", response_model=List[EventResponse])
async def list_events(
    status: Optional[str] = None,
    event_category: Optional[str] = None,  # Filter by 'event' or 'challenge'
    limit: int = 50,
    session: AsyncSession = Depends(get_session)
):
    """
    Get list of events.
    
    Args:
        status: Optional filter by status (draft, active, completed, cancelled)
        event_category: Optional filter by category ('event' for competitions, 'challenge' for company challenges)
        limit: Maximum number of events to return (default: 50, max: 100)
        
    Returns:
        List of events
    """
    try:
        limit = min(limit, 100)
        
        query = select(Event)
        
        if status:
            query = query.where(Event.status == status)
        
        if event_category:
            query = query.where(Event.event_category == event_category)
        
        query = query.order_by(Event.created_at.desc()).limit(limit)
        
        result = await session.execute(query)
        events = result.scalars().all()
        
        # Get participant counts
        event_list = []
        for event in events:
            participant_count_result = await session.execute(
                select(EventParticipant).where(EventParticipant.event_id == event.event_id)
            )
            participant_count = len(participant_count_result.scalars().all())
            
            event_list.append(EventResponse(
                event_id=event.event_id,
                name=event.name,
                description=event.description,
                created_by=event.created_by,
                start_date=event.start_date.isoformat() if event.start_date else None,
                end_date=event.end_date.isoformat() if event.end_date else None,
                status=event.status,
                type=event.type,
                event_category=getattr(event, 'event_category', 'challenge'),  # Default to 'challenge' for backward compatibility
                rules=event.rules,
                auto_approval_enabled=event.auto_approval_enabled,
                created_at=event.created_at.isoformat() if event.created_at else "",
                participant_count=participant_count
            ))
        
        return event_list
        
    except Exception as e:
        logger.error(f"Error fetching events: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch events: {str(e)}")


@router.get("/events/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str = Path(..., description="Event ID"),
    session: AsyncSession = Depends(get_session)
):
    """
    Get event details by ID.
    
    Args:
        event_id: Event ID
        
    Returns:
        Event details
    """
    try:
        event = await session.get(Event, event_id)
        
        if not event:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        # Get participant count
        participant_count_result = await session.execute(
            select(EventParticipant).where(EventParticipant.event_id == event_id)
        )
        participant_count = len(participant_count_result.scalars().all())
        
        return EventResponse(
            event_id=event.event_id,
            name=event.name,
            description=event.description,
            created_by=event.created_by,
            start_date=event.start_date.isoformat() if event.start_date else None,
            end_date=event.end_date.isoformat() if event.end_date else None,
            status=event.status,
            type=event.type,
            event_category=getattr(event, 'event_category', 'challenge'),
            rules=event.rules,
            auto_approval_enabled=event.auto_approval_enabled,
            created_at=event.created_at.isoformat() if event.created_at else "",
            participant_count=participant_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching event {event_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch event: {str(e)}")


@router.put("/events/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str = Path(..., description="Event ID"),
    event_update: EventUpdateRequest = ...,
    current_user: dict = Depends(require_hr_admin),  # Require HR admin
    session: AsyncSession = Depends(get_session)
):
    """
    Update event details (HR only).
    
    Args:
        event_id: Event ID
        event_update: Fields to update
        
    Returns:
        Updated event details
    """
    try:
        event = await session.get(Event, event_id)
        
        if not event:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        # Update fields if provided
        if event_update.name is not None:
            event.name = event_update.name
        if event_update.description is not None:
            event.description = event_update.description
        if event_update.start_date is not None:
            event.start_date = event_update.start_date
        if event_update.end_date is not None:
            event.end_date = event_update.end_date
        if event_update.status is not None:
            event.status = event_update.status
        if event_update.type is not None:
            event.type = event_update.type
        if event_update.rules is not None:
            event.rules = event_update.rules
        if event_update.auto_approval_enabled is not None:
            event.auto_approval_enabled = event_update.auto_approval_enabled
        
        await session.commit()
        await session.refresh(event)
        
        logger.info(f"Event {event_id} updated")
        
        # Get participant count
        participant_count_result = await session.execute(
            select(EventParticipant).where(EventParticipant.event_id == event_id)
        )
        participant_count = len(participant_count_result.scalars().all())
        
        return EventResponse(
            event_id=event.event_id,
            name=event.name,
            description=event.description,
            created_by=event.created_by,
            start_date=event.start_date.isoformat() if event.start_date else None,
            end_date=event.end_date.isoformat() if event.end_date else None,
            status=event.status,
            type=event.type,
            event_category=getattr(event, 'event_category', 'challenge'),
            rules=event.rules,
            auto_approval_enabled=event.auto_approval_enabled,
            created_at=event.created_at.isoformat() if event.created_at else "",
            participant_count=participant_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating event {event_id}: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update event: {str(e)}")


@router.post("/events/{event_id}/join")
async def join_event(
    event_id: str = Path(..., description="Event ID"),
    join_request: JoinEventRequest = ...,
    session: AsyncSession = Depends(get_session)
):
    """
    Employee endpoint to join an event.
    
    Args:
        event_id: Event ID to join
        join_request: Contains user_id and optional team_id
        
    Returns:
        Success response
    """
    try:
        # Check if event exists
        event = await session.get(Event, event_id)
        if not event:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        # Check if event is joinable (not cancelled, not completed)
        if event.status == 'cancelled':
            raise HTTPException(status_code=400, detail="Cannot join a cancelled event")
        if event.status == 'completed':
            raise HTTPException(status_code=400, detail="Cannot join a completed event")
        
        # Check if user is already a participant
        existing_participant = await session.execute(
            select(EventParticipant).where(
                EventParticipant.event_id == event_id,
                EventParticipant.user_id == join_request.user_id
            )
        )
        if existing_participant.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="User is already a participant in this event")
        
        # If team_id provided, verify team exists and belongs to event
        if join_request.team_id:
            team = await session.get(Team, join_request.team_id)
            if not team:
                raise HTTPException(status_code=404, detail=f"Team {join_request.team_id} not found")
            if team.event_id != event_id:
                raise HTTPException(status_code=400, detail="Team does not belong to this event")
        
        # Create participant record
        participant_id = str(uuid.uuid4())
        participant = EventParticipant(
            participant_id=participant_id,
            event_id=event_id,
            user_id=join_request.user_id,
            team_id=join_request.team_id,
            status='active'
        )
        
        session.add(participant)
        await session.commit()
        await session.refresh(participant)
        
        # Auto-rank: If this is a competitive event and only 1 participant, automatically rank them 1st
        if getattr(event, 'event_category', 'challenge') == 'event':
            from datetime import datetime as dt, timezone
            active_participants_result = await session.execute(
                select(EventParticipant).where(
                    EventParticipant.event_id == event_id,
                    EventParticipant.status == 'active'
                )
            )
            active_participants = active_participants_result.scalars().all()
            
            if len(active_participants) == 1:
                # Only one participant - automatically rank them 1st (10 points)
                participant.position = 1
                participant.points = 10
                participant.ranked_at = dt.now(timezone.utc)
                await session.commit()
                logger.info(f"Auto-ranked single participant {join_request.user_id} as 1st place in event {event_id}")
        
        logger.info(f"User {join_request.user_id} joined event {event_id}")
        
        # Publish event.joined notification
        try:
            import json
            from datetime import datetime, timezone
            from redis.asyncio import Redis
            import os
            
            notification_event_id = str(uuid.uuid4())
            timestamp = datetime.now(timezone.utc).isoformat()
            
            event_data = {
                "userId": join_request.user_id,
                "eventId": event_id,
                "eventName": event.name,
                "message": f"Challenge {event.name} joined",
                "title": "Challenge Joined"
            }
            
            notification_event = {
                "eventId": notification_event_id,
                "eventType": "event.joined",
                "timestamp": timestamp,
                "data": event_data
            }
            
            payload = json.dumps(notification_event)
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis_client = Redis.from_url(redis_url, decode_responses=False)
            await redis_client.xadd("workouts", {"payload": payload})
            await redis_client.aclose()
            
            logger.info(f"Event joined notification event published: {notification_event_id}")
        except Exception as e:
            logger.error(f"Failed to publish event joined notification: {e}")
        
        return {
            "status": "success",
            "message": f"Successfully joined event {event_id}",
            "participant_id": participant_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error joining event {event_id}: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to join event: {str(e)}")


class LeaveEventRequest(BaseModel):
    user_id: str

@router.post("/events/{event_id}/leave")
async def leave_event(
    event_id: str = Path(..., description="Event ID"),
    request: LeaveEventRequest = ...,
    session: AsyncSession = Depends(get_session)
):
    """
    Employee endpoint to leave an event.
    
    Args:
        event_id: Event ID to leave
        user_id: User ID leaving the event
        
    Returns:
        Success response
    """
    try:
        user_id = request.user_id
        # Find participant
        result = await session.execute(
            select(EventParticipant).where(
                EventParticipant.event_id == event_id,
                EventParticipant.user_id == user_id
            )
        )
        participant = result.scalar_one_or_none()
        
        if not participant:
            raise HTTPException(status_code=404, detail="User is not a participant in this event")
        
        # Update status to withdrawn
        participant.status = 'withdrawn'
        await session.commit()
        
        logger.info(f"User {user_id} left event {event_id}")
        
        return {
            "status": "success",
            "message": f"Successfully left event {event_id}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error leaving event {event_id}: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to leave event: {str(e)}")


class ParticipantWithWorkouts(BaseModel):
    user_id: str
    participant_id: str
    joined_at: str
    status: str
    has_pending_workouts: bool
    pending_workout_count: int


@router.get("/events/{event_id}/check-join")
async def check_user_joined(
    event_id: str = Path(..., description="Event ID"),
    current_user_id: Optional[str] = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session)
):
    """
    Check if current user has joined an event.
    
    Args:
        event_id: Event ID
        current_user_id: Current authenticated user ID
        
    Returns:
        Object with joined status
    """
    try:
        if not current_user_id:
            return {"joined": False}
        
        result = await session.execute(
            select(EventParticipant).where(
                EventParticipant.event_id == event_id,
                EventParticipant.user_id == current_user_id,
                EventParticipant.status == 'active'
            )
        )
        participant = result.scalar_one_or_none()
        
        return {"joined": participant is not None}
        
    except Exception as e:
        logger.error(f"Error checking join status for event {event_id}: {e}")
        return {"joined": False}


@router.get("/events/{event_id}/participants", response_model=List[ParticipantWithWorkouts])
async def get_event_participants(
    event_id: str = Path(..., description="Event ID"),
    current_user: dict = Depends(require_hr_admin),  # HR only
    session: AsyncSession = Depends(get_session)
):
    """
    Get all participants for an event with their pending workout status.
    HR admin only.
    
    Args:
        event_id: Event ID
        current_user: Current authenticated HR admin user
        
    Returns:
        List of participants with pending workout information
    """
    try:
        # Get all participants
        participants_result = await session.execute(
            select(EventParticipant).where(
                EventParticipant.event_id == event_id,
                EventParticipant.status == 'active'
            )
        )
        participants = participants_result.scalars().all()
        
        participant_list = []
        for participant in participants:
            # Check for pending workouts for this participant in this event
            pending_workouts_result = await session.execute(
                select(Workout).where(
                    Workout.event_id == event_id,
                    Workout.user_id == participant.user_id,
                    Workout.status == 'pending',
                    Workout.category == 'challenge'
                )
            )
            pending_workouts = pending_workouts_result.scalars().all()
            
            participant_list.append(ParticipantWithWorkouts(
                user_id=participant.user_id,
                participant_id=participant.participant_id,
                joined_at=participant.joined_at.isoformat() if participant.joined_at else "",
                status=participant.status,
                has_pending_workouts=len(pending_workouts) > 0,
                pending_workout_count=len(pending_workouts)
            ))
        
        return participant_list
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching participants for event {event_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch participants: {str(e)}")


class ApproveParticipantRequest(BaseModel):
    rejection_reason: Optional[str] = None  # Optional, only for rejection


@router.post("/events/{event_id}/participants/{user_id}/approve")
async def approve_participant_challenge(
    event_id: str = Path(..., description="Event ID"),
    user_id: str = Path(..., description="User ID"),
    current_user: dict = Depends(require_hr_admin),  # HR only
    session: AsyncSession = Depends(get_session)
):
    """
    Approve a participant's entire challenge participation.
    This approves all pending workouts for this participant in this challenge.
    HR admin only.
    
    Args:
        event_id: Event ID
        user_id: User ID of participant to approve
        current_user: Current authenticated HR admin user
        
    Returns:
        Success response with number of workouts approved
    """
    try:
        # Get all pending challenge workouts for this participant in this event
        pending_workouts_result = await session.execute(
            select(Workout).where(
                Workout.event_id == event_id,
                Workout.user_id == user_id,
                Workout.status == 'pending',
                Workout.category == 'challenge'
            )
        )
        pending_workouts = pending_workouts_result.scalars().all()
        
        if not pending_workouts:
            raise HTTPException(status_code=400, detail="No pending workouts found for this participant")
        
        approved_count = 0
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        for workout in pending_workouts:
            workout.status = 'approved'
            workout.approved_by = current_user["user_id"]
            workout.approved_at = current_time
            approved_count += 1
            
            # Publish workout event for achievements (100 points)
            workout_data = {
                "workoutId": workout.workout_id,
                "userId": workout.user_id,
                "eventId": workout.event_id,
                "type": workout.type,
                "duration": workout.duration,
                "distance": workout.distance,
                "calories": workout.calories,
                "category": workout.category,
                "status": workout.status
            }
            try:
                await publish_workout_event(workout_data)
                logger.info(f"Workout {workout.workout_id} approved and event published")
            except Exception as e:
                logger.error(f"Failed to publish workout event after approval: {e}")
        
        await session.commit()
        
        # Send notification to participant
        try:
            import json
            from datetime import datetime, timezone
            from redis.asyncio import Redis
            import os
            
            event = await session.get(Event, event_id)
            notification_event_id = str(uuid.uuid4())
            timestamp = datetime.now(timezone.utc).isoformat()
            
            notification_data = {
                "userId": user_id,
                "eventId": event_id,
                "eventName": event.name if event else "Challenge",
                "message": f"Your challenge participation in '{event.name if event else 'Challenge'}' has been approved! {approved_count} workout(s) approved.",
                "title": "Challenge Approved"
            }
            
            notification_event = {
                "eventId": notification_event_id,
                "eventType": "challenge.approved",
                "timestamp": timestamp,
                "data": notification_data
            }
            
            payload = json.dumps(notification_event)
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis_client = Redis.from_url(redis_url, decode_responses=False)
            await redis_client.xadd("workouts", {"payload": payload})
            await redis_client.aclose()
            
            logger.info(f"Challenge approval notification published: {notification_event_id}")
        except Exception as e:
            logger.error(f"Failed to publish approval notification: {e}")
        
        return {
            "status": "success",
            "message": f"Approved {approved_count} workout(s) for participant",
            "approved_count": approved_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving participant challenge: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to approve participant: {str(e)}")


@router.post("/events/{event_id}/participants/{user_id}/reject")
async def reject_participant_challenge(
    event_id: str = Path(..., description="Event ID"),
    user_id: str = Path(..., description="User ID"),
    reject_request: ApproveParticipantRequest = ...,
    current_user: dict = Depends(require_hr_admin),  # HR only
    session: AsyncSession = Depends(get_session)
):
    """
    Reject a participant's entire challenge participation.
    This rejects all pending workouts for this participant in this challenge.
    HR admin only.
    
    Args:
        event_id: Event ID
        user_id: User ID of participant to reject
        reject_request: Contains optional rejection_reason
        current_user: Current authenticated HR admin user
        
    Returns:
        Success response with number of workouts rejected
    """
    try:
        # Get all pending challenge workouts for this participant in this event
        pending_workouts_result = await session.execute(
            select(Workout).where(
                Workout.event_id == event_id,
                Workout.user_id == user_id,
                Workout.status == 'pending',
                Workout.category == 'challenge'
            )
        )
        pending_workouts = pending_workouts_result.scalars().all()
        
        if not pending_workouts:
            raise HTTPException(status_code=400, detail="No pending workouts found for this participant")
        
        rejected_count = 0
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        for workout in pending_workouts:
            workout.status = 'rejected'
            workout.approved_by = current_user["user_id"]
            workout.approved_at = current_time
            workout.rejection_reason = reject_request.rejection_reason or "Challenge participation rejected"
            rejected_count += 1
        
        await session.commit()
        
        # Send notification to participant
        try:
            import json
            from datetime import datetime, timezone
            from redis.asyncio import Redis
            import os
            
            event = await session.get(Event, event_id)
            notification_event_id = str(uuid.uuid4())
            timestamp = datetime.now(timezone.utc).isoformat()
            
            notification_data = {
                "userId": user_id,
                "eventId": event_id,
                "eventName": event.name if event else "Challenge",
                "message": f"Your challenge participation in '{event.name if event else 'Challenge'}' has been rejected. {rejected_count} workout(s) rejected.",
                "title": "Challenge Rejected",
                "rejection_reason": reject_request.rejection_reason
            }
            
            notification_event = {
                "eventId": notification_event_id,
                "eventType": "challenge.rejected",
                "timestamp": timestamp,
                "data": notification_data
            }
            
            payload = json.dumps(notification_event)
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis_client = Redis.from_url(redis_url, decode_responses=False)
            await redis_client.xadd("workouts", {"payload": payload})
            await redis_client.aclose()
            
            logger.info(f"Challenge rejection notification published: {notification_event_id}")
        except Exception as e:
            logger.error(f"Failed to publish rejection notification: {e}")
        
        return {
            "status": "success",
            "message": f"Rejected {rejected_count} workout(s) for participant",
            "rejected_count": rejected_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rejecting participant challenge: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to reject participant: {str(e)}")


# ==================== EVENT RANKING ENDPOINTS ====================

class RankParticipantRequest(BaseModel):
    position: int  # 1-10 (1st place = 10 points, 2nd = 9, ..., 10th = 1)
    user_id: str


class UpdateRankingsRequest(BaseModel):
    rankings: List[RankParticipantRequest]  # List of user_id and position pairs


@router.post("/events/{event_id}/rank-participants")
async def rank_event_participants(
    event_id: str = Path(..., description="Event ID"),
    rankings_request: UpdateRankingsRequest = ...,
    current_user: dict = Depends(require_hr_admin),  # HR only
    session: AsyncSession = Depends(get_session)
):
    """
    HR admin endpoint to manually rank participants in a competitive event.
    Only the event creator can rank participants.
    Positions 1-10 get points: 1st=10, 2nd=9, ..., 10th=1
    
    Args:
        event_id: Event ID
        rankings_request: List of user_id and position pairs
        
    Returns:
        Success response with updated rankings
    """
    try:
        # Verify event exists and is a competitive event
        event = await session.get(Event, event_id)
        if not event:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        if getattr(event, 'event_category', 'challenge') != 'event':
            raise HTTPException(status_code=400, detail="Ranking is only available for competitive events")
        
        # Verify current user is the event creator
        if event.created_by != current_user["user_id"]:
            raise HTTPException(status_code=403, detail="Only the event creator can rank participants")
        
        # Validate positions (1-10 only)
        positions = [r.position for r in rankings_request.rankings]
        if any(p < 1 or p > 10 for p in positions):
            raise HTTPException(status_code=400, detail="Positions must be between 1 and 10")
        
        if len(set(positions)) != len(positions):
            raise HTTPException(status_code=400, detail="Each position can only be assigned to one participant")
        
        # Update rankings
        from datetime import timezone
        current_time = datetime.now(timezone.utc)
        
        updated_count = 0
        for ranking in rankings_request.rankings:
            # Find participant
            participant_result = await session.execute(
                select(EventParticipant).where(
                    EventParticipant.event_id == event_id,
                    EventParticipant.user_id == ranking.user_id,
                    EventParticipant.status == 'active'
                )
            )
            participant = participant_result.scalar_one_or_none()
            
            if participant:
                # Calculate points: 1st = 10, 2nd = 9, ..., 10th = 1
                points = 11 - ranking.position
                participant.position = ranking.position
                participant.points = points
                participant.ranked_at = current_time
                updated_count += 1
        
        await session.commit()
        
        logger.info(f"Updated rankings for {updated_count} participants in event {event_id}")
        
        return {
            "status": "success",
            "message": f"Rankings updated for {updated_count} participant(s)",
            "updated_count": updated_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ranking participants: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to rank participants: {str(e)}")


class EventLeaderboardEntry(BaseModel):
    user_id: str
    position: Optional[int]
    points: Optional[int]
    ranked_at: Optional[str]


@router.get("/events/{event_id}/leaderboard", response_model=List[EventLeaderboardEntry])
async def get_event_leaderboard(
    event_id: str = Path(..., description="Event ID"),
    session: AsyncSession = Depends(get_session)
):
    """
    Get leaderboard for a competitive event (top 10 ranked participants).
    
    Args:
        event_id: Event ID
        
    Returns:
        List of leaderboard entries sorted by position (1st to 10th)
    """
    try:
        event = await session.get(Event, event_id)
        if not event:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        # Get ranked participants (top 10)
        participants_result = await session.execute(
            select(EventParticipant).where(
                EventParticipant.event_id == event_id,
                EventParticipant.status == 'active',
                EventParticipant.position.isnot(None)
            ).order_by(EventParticipant.position.asc()).limit(10)
        )
        participants = participants_result.scalars().all()
        
        leaderboard = []
        for participant in participants:
            leaderboard.append(EventLeaderboardEntry(
                user_id=participant.user_id,
                position=participant.position,
                points=participant.points,
                ranked_at=participant.ranked_at.isoformat() if participant.ranked_at else None
            ))
        
        return leaderboard
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching event leaderboard: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch leaderboard: {str(e)}")