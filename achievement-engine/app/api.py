from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import os

from .db import get_session
from .models import Achievement
from .events import publish_achievement_event

router = APIRouter()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")


class HealthResponse(BaseModel):
    """Health check response schema"""
    status: str
    service: str


class AchievementResponse(BaseModel):
    """Achievement response schema"""
    achievement_id: str
    user_id: str
    type: str
    level: str
    points: int
    reason: Optional[str] = None
    is_provisional: Optional[bool] = False
    validated_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/health", response_model=HealthResponse)
async def health():
    """
    Health check endpoint.
    
    Returns:
        HealthResponse: Service health status
    """
    return {
        "status": "ok",
        "service": "achievement-engine"
    }


@router.get("/achievements/{user_id}", response_model=List[AchievementResponse])
async def get_achievements(
    user_id: str,
    session: AsyncSession = Depends(get_session)
):
    """
    Get all achievements for a specific user.
    
    Args:
        user_id: User ID to query achievements for
        session: Database session dependency
        
    Returns:
        List of achievements for the user
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        result = await session.execute(
            select(Achievement).where(Achievement.user_id == user_id)
        )
        achievements = result.scalars().all()
        
        return achievements
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch achievements: {str(e)}")