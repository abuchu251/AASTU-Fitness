"""API endpoints for leaderboard service."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.logic import get_top_n

router = APIRouter()


class LeaderboardEntry(BaseModel):
    """Leaderboard entry response model."""
    user_id: str
    total_points: int
    rank: int | None

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    service: str


@router.get("/leaderboard/top", response_model=List[LeaderboardEntry])
async def get_leaderboard_top(
    n: int = Query(default=10, ge=1, le=100, description="Number of top users to return"),
    event_id: Optional[str] = Query(default=None, description="Optional event ID for event-scoped leaderboard"),
    session: AsyncSession = Depends(get_session)
):
    """
    Get top N users from the leaderboard (global or event-scoped).
    
    Args:
        n: Number of top users to return (1-100)
        event_id: Optional event ID to get event-specific leaderboard. If not provided, returns global leaderboard.
        session: Database session dependency
        
    Returns:
        List of leaderboard entries ordered by total_points DESC
    """
    return await get_top_n(session, n, event_id)


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    return HealthResponse(status="ok", service="analytics-leaderboard")
