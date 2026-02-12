"""API endpoints for notification service."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Path
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db import get_session
from app.models import Notification
from app.logic import persist_notification, send_and_update

router = APIRouter()


class NotificationResponse(BaseModel):
    """Notification response model."""
    id: int
    notification_id: str
    event_type: str
    channel: str
    status: str
    created_at: str
    payload: dict

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    service: str


class TestNotificationRequest(BaseModel):
    """Test notification request model."""
    event_type: str
    payload: dict
    channel: Optional[str] = "console"


@router.get("/notifications/{user_id}", response_model=List[NotificationResponse])
async def get_notifications(
    user_id: str = Path(..., description="User ID to get notifications for"),
    status: Optional[str] = Query(None, description="Filter by status (pending, sent, failed)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of notifications to return"),
    session: AsyncSession = Depends(get_session)
):
    """
    Get notifications for a user.
    
    Args:
        user_id: User ID
        status: Optional status filter
        limit: Maximum number of notifications to return
        session: Database session dependency
        
    Returns:
        List of notifications for the user
    """
    query = select(Notification).where(Notification.user_id == user_id)
    
    if status:
        query = query.where(Notification.status == status)
    
    query = query.order_by(Notification.created_at.desc()).limit(limit)
    
    result = await session.execute(query)
    notifications = result.scalars().all()
    
    # Convert to response models with proper datetime serialization
    return [
        NotificationResponse(
            id=n.id,
            notification_id=n.notification_id,
            event_type=n.event_type,
            channel=n.channel,
            status=n.status,
            created_at=n.created_at.isoformat() if n.created_at else "",
            payload=n.payload if isinstance(n.payload, dict) else {}
        )
        for n in notifications
    ]


@router.post("/notifications/send-test/{user_id}")
async def send_test_notification(
    user_id: str = Path(..., description="User ID to send test notification to"),
    request: TestNotificationRequest = ...,
    session: AsyncSession = Depends(get_session)
):
    """
    Create and send a test notification (useful for demos).
    
    Args:
        user_id: User ID to send notification to
        request: Test notification request with event_type, payload, and optional channel
        session: Database session dependency
        
    Returns:
        Success message with notification details
    """
    # Build notification dictionary
    notification_dict = {
        "user_id": user_id,
        "event_type": request.event_type,
        "channel": request.channel or "console",
        "payload": request.payload
    }
    
    # Persist notification
    await persist_notification(session, notification_dict)
    await session.flush()
    
    # Fetch the persisted notification
    result = await session.execute(
        select(Notification)
        .where(Notification.user_id == user_id)
        .where(Notification.event_type == request.event_type)
        .where(Notification.status == "pending")
        .order_by(Notification.created_at.desc())
        .limit(1)
    )
    notification_row = result.scalar_one_or_none()
    
    if notification_row:
        # Attempt to send
        send_success = await send_and_update(session, notification_row)
        await session.commit()
        
        return {
            "message": "Test notification created and sent" if send_success else "Test notification created but failed to send",
            "notification_id": notification_row.notification_id,
            "status": notification_row.status,
            "channel": notification_row.channel
        }
    else:
        await session.rollback()
        return {
            "message": "Failed to create test notification",
            "error": "Could not retrieve persisted notification"
        }


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    return HealthResponse(status="ok", service="notification-service")
