"""Tests for consumer functionality."""
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, Notification, ProcessedEvents
from app.consumer import consume_messages, process_message
from app.logic import persist_notification
from app.idempotency import mark_processed


@pytest.fixture
async def db_session():
    """Create a test database session using in-memory SQLite."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session factory
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


@pytest.mark.asyncio
async def test_consumer_processes_workout_message(monkeypatch, db_session):
    """Test that consumer processes workout messages correctly."""
    # Sample workout message
    workout_event = {
        "eventId": "evt-workout-123",
        "eventType": "workout.recorded",
        "timestamp": "2024-01-01T00:00:00Z",
        "data": {
            "userId": "user-123",
            "workoutId": "workout-456",
            "duration": 30
        }
    }
    
    message_data = {
        b"payload": json.dumps(workout_event).encode("utf-8")
    }
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.xack = AsyncMock()
    
    # Mock async_sessionmaker to return our test session
    mock_sessionmaker = MagicMock()
    mock_sessionmaker.return_value.__aenter__ = AsyncMock(return_value=db_session)
    mock_sessionmaker.return_value.__aexit__ = AsyncMock(return_value=None)
    
    # Mock send_console
    mock_send_console = AsyncMock(return_value=True)
    
    # Mock mark_processed
    mock_mark_processed = AsyncMock(return_value=True)
    
    with patch("app.consumer.redis_client", mock_redis):
        with patch("app.consumer.async_sessionmaker", mock_sessionmaker):
            with patch("app.channels.send_console", mock_send_console):
                with patch("app.idempotency.mark_processed", mock_mark_processed):
                    await process_message("workouts", "msg-123", message_data)
                    await db_session.commit()
    
    # Verify notification was persisted
    from sqlalchemy import select
    result = await db_session.execute(
        select(Notification).where(Notification.user_id == "user-123")
    )
    notifications = result.scalars().all()
    
    assert len(notifications) > 0
    assert notifications[0].event_type == "workout.recorded"
    assert notifications[0].channel == "console"  # Default channel
    
    # Verify send_console was called
    mock_send_console.assert_called_once()
    
    # Verify mark_processed was called
    mock_mark_processed.assert_called_once_with(db_session, "evt-workout-123")
    
    # Verify XACK was called
    mock_redis.xack.assert_called_once_with("workouts", "notify-group", "msg-123")


@pytest.mark.asyncio
async def test_consumer_processes_achievement_message(monkeypatch, db_session):
    """Test that consumer processes achievement messages correctly."""
    # Sample achievement message
    achievement_event = {
        "eventId": "evt-ach-456",
        "eventType": "achievement.unlocked",
        "timestamp": "2024-01-01T00:00:00Z",
        "data": {
            "userId": "user-456",
            "achievementId": "ach-001",
            "level": 1,
            "points": 100,
            "userEmail": "user@example.com"  # This should trigger email channel
        }
    }
    
    message_data = {
        b"payload": json.dumps(achievement_event).encode("utf-8")
    }
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.xack = AsyncMock()
    
    # Mock async_sessionmaker
    mock_sessionmaker = MagicMock()
    mock_sessionmaker.return_value.__aenter__ = AsyncMock(return_value=db_session)
    mock_sessionmaker.return_value.__aexit__ = AsyncMock(return_value=None)
    
    # Mock send_email (since userEmail is present)
    mock_send_email = AsyncMock(return_value=True)
    
    # Mock mark_processed
    mock_mark_processed = AsyncMock(return_value=True)
    
    with patch("app.consumer.redis_client", mock_redis):
        with patch("app.consumer.async_sessionmaker", mock_sessionmaker):
            with patch("app.channels.send_email", mock_send_email):
                with patch("app.idempotency.mark_processed", mock_mark_processed):
                    await process_message("achievements", "msg-456", message_data)
                    await db_session.commit()
    
    # Verify notification was persisted
    from sqlalchemy import select
    result = await db_session.execute(
        select(Notification).where(Notification.user_id == "user-456")
    )
    notifications = result.scalars().all()
    
    assert len(notifications) > 0
    assert notifications[0].event_type == "achievement.unlocked"
    assert notifications[0].channel == "email"  # Should use email because userEmail is present
    
    # Verify send_email was called
    mock_send_email.assert_called_once()
    
    # Verify mark_processed was called
    mock_mark_processed.assert_called_once_with(db_session, "evt-ach-456")
    
    # Verify XACK was called
    mock_redis.xack.assert_called_once_with("achievements", "notify-group", "msg-456")


@pytest.mark.asyncio
async def test_consumer_handles_idempotency(monkeypatch, db_session):
    """Test that consumer skips already processed events."""
    # Mark event as already processed
    from app.idempotency import mark_processed
    await mark_processed(db_session, "evt-already-processed")
    await db_session.commit()
    
    # Sample event
    event = {
        "eventId": "evt-already-processed",
        "eventType": "workout.recorded",
        "data": {"userId": "user-123"}
    }
    
    message_data = {
        b"payload": json.dumps(event).encode("utf-8")
    }
    
    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.xack = AsyncMock()
    
    # Mock async_sessionmaker
    mock_sessionmaker = MagicMock()
    mock_sessionmaker.return_value.__aenter__ = AsyncMock(return_value=db_session)
    mock_sessionmaker.return_value.__aexit__ = AsyncMock(return_value=None)
    
    with patch("app.consumer.redis_client", mock_redis):
        with patch("app.consumer.async_sessionmaker", mock_sessionmaker):
            await process_message("workouts", "msg-789", message_data)
            await db_session.commit()
    
    # Verify no new notification was created
    from sqlalchemy import select
    result = await db_session.execute(
        select(Notification).where(Notification.user_id == "user-123")
    )
    notifications = result.scalars().all()
    
    # Should have 0 notifications since event was already processed
    assert len(notifications) == 0
    
    # Verify XACK was still called (to remove from pending)
    mock_redis.xack.assert_called_once_with("workouts", "notify-group", "msg-789")
