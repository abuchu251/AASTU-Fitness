"""Main FastAPI application entry point."""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db, engine
from app.api import router
from app.consumer import run_consumer

# Global consumer task
consumer_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events.
    
    Handles startup and shutdown tasks including database initialization
    and consumer task management.
    """
    global consumer_task
    
    # Startup
    await init_db()
    
    # Start consumer background task
    consumer_task = asyncio.create_task(run_consumer())
    
    yield
    
    # Shutdown
    if consumer_task:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
    
    # Close database connections
    await engine.dispose()


# Create FastAPI app with lifespan
app = FastAPI(
    title="Analytics Leaderboard Service",
    description="Microservice for analytics and leaderboard functionality",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router, prefix="/api/v1", tags=["leaderboard"])


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    return {"status": "ok", "service": "analytics-leaderboard"}


if __name__ == "__main__":
    import uvicorn
    import os
    
    port = int(os.getenv("SERVICE_PORT", "8020"))
    uvicorn.run(app, host="0.0.0.0", port=port)
