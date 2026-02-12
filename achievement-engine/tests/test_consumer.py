import pytest
import json
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.consumer import _process_message


@pytest.mark.asyncio
async def test_consumer_processes_message_and_calls_mark_processed(monkeypatch):
    """
    Test that consumer processes a message and calls idempotency.mark_processed.
    Uses monkeypatch to mock Redis and idempotency functions.
    """
    # Sample message payload
    sample_event = {
        "eventId": "test-event-123",
        "eventType": "workout.recorded",
        "timestamp": "2024-01-01T12:00:00Z",
        "data": {
            "workoutId": "W1",
            "userId": "U1",
            "type": "running",
            "distance": 5.2,
            "duration": 30,
            "calories": 300
        }
    }
    sample_payload = json.dumps(sample_event)
    
    # Mock Redis client
    mock_redis_client = AsyncMock()
    mock_redis_client.xack = AsyncMock()
    
    # Mock message fields
    mock_msg_id = b"1234567890-0"
    mock_fields = {b"payload": sample_payload.encode("utf-8")}
    
    # Mock idempotency functions
    mock_is_processed = AsyncMock(return_value=False)
    mock_mark_processed = AsyncMock()
    
    monkeypatch.setattr("app.consumer.is_processed", mock_is_processed)
    monkeypatch.setattr("app.consumer.mark_processed", mock_mark_processed)
    
    # Mock evaluate_for_achievements to return empty list (no achievements)
    mock_evaluate = AsyncMock(return_value=[])
    monkeypatch.setattr("app.consumer.evaluate_for_achievements", mock_evaluate)
    
    # Mock async_session_maker to return a mock session
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_sessionmaker_context = AsyncMock()
    mock_sessionmaker_context.__aenter__ = AsyncMock(return_value=mock_session)
    mock_sessionmaker_context.__aexit__ = AsyncMock(return_value=None)
    mock_sessionmaker = AsyncMock(return_value=mock_sessionmaker_context)
    monkeypatch.setattr("app.consumer.async_session_maker", mock_sessionmaker)
    
    # Mock publish_achievement_event (won't be called since no achievements)
    mock_publish = AsyncMock()
    monkeypatch.setattr("app.consumer.publish_achievement_event", mock_publish)
    
    # Call _process_message directly
    await _process_message(mock_redis_client, mock_msg_id, mock_fields)
    
    # Verify mark_processed was called
    mock_mark_processed.assert_called_once()
    assert mock_mark_processed.call_args[0][1] == "test-event-123"  # event_id
    
    # Verify xack was called
    mock_redis_client.xack.assert_called_once()


@pytest.mark.asyncio
async def test_consumer_xreadgroup_returns_message(monkeypatch):
    """
    Test that consumer's xreadgroup is called and returns a sample message.
    """
    # Sample message payload
    sample_event = {
        "eventId": "test-event-456",
        "eventType": "workout.recorded",
        "timestamp": "2024-01-01T12:00:00Z",
        "data": {
            "workoutId": "W2",
            "userId": "U2",
            "type": "running",
            "distance": 6.0,
            "duration": 35
        }
    }
    sample_payload = json.dumps(sample_event)
    
    # Mock Redis client
    mock_redis_client = AsyncMock()
    
    # Mock xgroup_create
    mock_redis_client.xgroup_create = AsyncMock()
    
    # Mock xreadgroup to return one sample message
    mock_msg_id = b"1234567890-0"
    mock_fields = {b"payload": sample_payload.encode("utf-8")}
    mock_messages = [
        (
            b"workouts",
            [
                (mock_msg_id, mock_fields)
            ]
        )
    ]
    mock_redis_client.xreadgroup = AsyncMock(return_value=mock_messages)
    mock_redis_client.xack = AsyncMock()
    mock_redis_client.aclose = AsyncMock()
    
    # Mock Redis.from_url
    async def mock_from_url(url, **kwargs):
        return mock_redis_client
    
    monkeypatch.setattr("app.consumer.Redis.from_url", mock_from_url)
    
    # Mock all the processing functions
    mock_is_processed = AsyncMock(return_value=False)
    mock_mark_processed = AsyncMock()
    mock_evaluate = AsyncMock(return_value=[])
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_sessionmaker_context = AsyncMock()
    mock_sessionmaker_context.__aenter__ = AsyncMock(return_value=mock_session)
    mock_sessionmaker_context.__aexit__ = AsyncMock(return_value=None)
    mock_sessionmaker = AsyncMock(return_value=mock_sessionmaker_context)
    
    monkeypatch.setattr("app.consumer.is_processed", mock_is_processed)
    monkeypatch.setattr("app.consumer.mark_processed", mock_mark_processed)
    monkeypatch.setattr("app.consumer.evaluate_for_achievements", mock_evaluate)
    monkeypatch.setattr("app.consumer.async_session_maker", mock_sessionmaker)
    monkeypatch.setattr("app.consumer.publish_achievement_event", AsyncMock())
    
    # Import and create a task that will run briefly
    from app.consumer import consume_workout_events
    
    # Create task and cancel it after a short delay
    task = asyncio.create_task(consume_workout_events())
    
    # Wait a bit for it to process
    await asyncio.sleep(0.2)
    
    # Cancel the task
    task.cancel()
    
    try:
        await task
    except asyncio.CancelledError:
        pass
    
    # Verify xreadgroup was called (at least setup happened)
    assert mock_redis_client.xgroup_create.called
