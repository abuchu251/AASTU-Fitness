import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import router
from app.db import init_db, engine
from app.consumer import consume_workout_events
from loguru import logger

app = FastAPI(title="Achievement Engine Service")

# Store consumer task reference for graceful shutdown
consumer_task: asyncio.Task = None

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure as needed for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include router
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """
    Initialize database and start consumer on startup.
    """
    global consumer_task
    
    # Initialize database
    logger.info("Initializing database...")
    try:
        await init_db()
        logger.info("Database tables initialized (using init_db - use Alembic migrations in production)")
    except Exception as e:
        logger.warning(
            f"Database initialization failed: {e}. "
            "In production, ensure Alembic migrations have been run."
        )
    
    # Start consumer as background task
    logger.info("Starting consumer background task...")
    consumer_task = asyncio.create_task(consume_workout_events())
    logger.info("Consumer background task started")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Gracefully shutdown: cancel consumer task and close database connections.
    """
    global consumer_task
    
    # Cancel and wait for consumer task
    if consumer_task and not consumer_task.done():
        logger.info("Cancelling consumer task...")
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            logger.info("Consumer task cancelled successfully")
        except Exception as e:
            logger.error(f"Error while cancelling consumer task: {e}")
    
    # Close database engine
    logger.info("Closing database connections...")
    try:
        await engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")
