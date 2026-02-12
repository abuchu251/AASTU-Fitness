"""
FastAPI endpoint for exposing resilience metrics.

Add this to your FastAPI app to expose metrics via HTTP endpoint.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any

from .metrics import get_metrics_collector

router = APIRouter()


class MetricsResponse(BaseModel):
    """Metrics response model."""
    metrics: Dict[str, Any]
    status: str = "ok"


@router.get("/metrics/resilience", response_model=MetricsResponse)
async def get_resilience_metrics():
    """
    Get resilience metrics.
    
    Returns:
        All resilience metrics including circuit breaker, retries, timeouts, etc.
    """
    metrics = get_metrics_collector()
    return MetricsResponse(metrics=metrics.get_metrics())


@router.post("/metrics/resilience/reset")
async def reset_metrics():
    """
    Reset all resilience metrics.
    
    Returns:
        Success message
    """
    metrics = get_metrics_collector()
    metrics.reset_metrics()
    return {"status": "ok", "message": "Metrics reset"}

