"""Main FastAPI application entry point."""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.db import init_db, engine
from app.api import router
from app.consumer import run_consumer
from app.websocket_manager import manager
from loguru import logger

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
    title="Notification Service",
    description="Microservice for handling notifications",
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
app.include_router(router, prefix="/api/v1", tags=["notifications"])


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    return {"status": "ok", "service": "notification-service"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates.
    
    Clients can connect to receive real-time notifications about:
    - New achievements
    - Leaderboard updates
    - New notifications
    """
    await manager.connect(websocket)
    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connection",
            "message": "Connected to notification service",
            "status": "connected"
        })
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages (ping/pong for keepalive)
                data = await websocket.receive_text()
                # Echo back or handle ping
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
            except WebSocketDisconnect:
                break
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)




if __name__ == "__main__":
    import uvicorn
    import os
    
    port = int(os.getenv("SERVICE_PORT", "8030"))
    uvicorn.run(app, host="0.0.0.0", port=port)
