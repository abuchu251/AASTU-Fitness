"""Tests for API endpoints."""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import AsyncMock, patch

from main import app
from app.models import Base, Notification
from app.db import get_session


@pytest.fixture
async def test_db_session():
    """Create a test database session."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


@pytest.fixture
async def client(test_db_session):
    """Create a test client with database dependency override."""
    # Override the get_session dependency
    async def override_get_session():
        yield test_db_session
    
    app.dependency_overrides[get_session] = override_get_session
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    # Clean up
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test the health check endpoint."""
    response = await client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "notification-service"


@pytest.mark.asyncio
async def test_send_test_notification(client):
    """Test POST /notifications/send-test/{user_id} creates a notification."""
    # Mock channel functions to avoid real email sending
    with patch("app.logic.send_console", new_callable=AsyncMock) as mock_console:
        mock_console.return_value = True
        
        response = await client.post(
            "/api/v1/notifications/send-test/user-123",
            json={
                "event_type": "test_event",
                "payload": {
                    "message": "Test notification",
                    "subject": "Test Subject"
                },
                "channel": "console"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "notification_id" in data
        assert data["channel"] == "console"
        assert "status" in data
        
        # Verify notification was created in database
        from sqlalchemy import select
        async with app.dependency_overrides[get_session]() as session:
            result = await session.execute(
                select(Notification).where(Notification.user_id == "user-123")
            )
            notifications = result.scalars().all()
            assert len(notifications) > 0
            assert notifications[0].event_type == "test_event"


@pytest.mark.asyncio
async def test_send_test_notification_email_channel(client):
    """Test POST /notifications/send-test/{user_id} with email channel."""
    # Mock email channel to avoid real email sending
    with patch("app.logic.send_email", new_callable=AsyncMock) as mock_email:
        mock_email.return_value = True
        
        response = await client.post(
            "/api/v1/notifications/send-test/user-456",
            json={
                "event_type": "test_email",
                "payload": {
                    "to": "user@example.com",
                    "subject": "Test Email",
                    "body": "Test email body"
                },
                "channel": "email"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["channel"] == "email"
        assert "notification_id" in data
