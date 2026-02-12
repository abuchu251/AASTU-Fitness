"""Tests for API endpoints."""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from app.models import Base, Leaderboard
from app.db import get_session
from app.logic import apply_achievement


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


@pytest.fixture
async def populated_db(test_db_session):
    """Populate database with test data."""
    # Create some test leaderboard entries
    achievements = [
        {
            "achievementId": f"ach-{i}",
            "userId": f"user-{i}",
            "level": 1,
            "points": (11 - i) * 10,  # user-1: 100, user-2: 90, ..., user-10: 10
            "reason": "Test achievement"
        }
        for i in range(1, 11)
    ]
    
    for achievement in achievements:
        await apply_achievement(test_db_session, achievement)
        await test_db_session.commit()


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test the health check endpoint."""
    response = await client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "analytics-leaderboard"


@pytest.mark.asyncio
async def test_get_leaderboard_top_default(client, populated_db):
    """Test GET /leaderboard/top with default n=10."""
    response = await client.get("/api/v1/leaderboard/top")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return 10 entries by default
    assert len(data) == 10
    assert isinstance(data, list)
    
    # Verify structure of each entry
    for entry in data:
        assert "user_id" in entry
        assert "total_points" in entry
        assert "rank" in entry
        assert isinstance(entry["user_id"], str)
        assert isinstance(entry["total_points"], int)
        assert isinstance(entry["rank"], (int, type(None)))
    
    # Verify entries are ordered by rank (ascending)
    ranks = [entry["rank"] for entry in data if entry["rank"] is not None]
    assert ranks == sorted(ranks)


@pytest.mark.asyncio
async def test_get_leaderboard_top_with_n(client, populated_db):
    """Test GET /leaderboard/top with custom n parameter."""
    response = await client.get("/api/v1/leaderboard/top?n=5")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return 5 entries
    assert len(data) == 5
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_leaderboard_top_empty_db(client):
    """Test GET /leaderboard/top with empty database."""
    response = await client.get("/api/v1/leaderboard/top")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return empty list
    assert data == []
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_leaderboard_top_n_validation(client):
    """Test GET /leaderboard/top with invalid n parameter."""
    # Test with n=0 (below minimum)
    response = await client.get("/api/v1/leaderboard/top?n=0")
    assert response.status_code == 422  # Validation error
    
    # Test with n=101 (above maximum)
    response = await client.get("/api/v1/leaderboard/top?n=101")
    assert response.status_code == 422  # Validation error
