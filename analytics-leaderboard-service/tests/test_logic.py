"""Tests for business logic."""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, Leaderboard
from app.logic import apply_achievement, get_top_n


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
async def test_apply_achievement_new_user(db_session: AsyncSession):
    """Test applying achievement to a new user."""
    achievement = {
        "achievementId": "ach-001",
        "userId": "user-123",
        "level": 1,
        "points": 100,
        "reason": "First workout completed",
        "created_at": "2024-01-01T00:00:00Z"
    }
    
    await apply_achievement(db_session, achievement)
    await db_session.commit()
    
    # Verify leaderboard entry was created
    from sqlalchemy import select
    result = await db_session.execute(
        select(Leaderboard).where(Leaderboard.user_id == "user-123")
    )
    entry = result.scalar_one_or_none()
    
    assert entry is not None
    assert entry.user_id == "user-123"
    assert entry.total_points == 100
    assert entry.rank == 1  # Should be ranked #1


@pytest.mark.asyncio
async def test_apply_achievement_existing_user(db_session: AsyncSession):
    """Test applying achievement to an existing user increments points."""
    # First achievement
    achievement1 = {
        "achievementId": "ach-001",
        "userId": "user-123",
        "level": 1,
        "points": 100,
        "reason": "First workout"
    }
    
    await apply_achievement(db_session, achievement1)
    await db_session.commit()
    
    # Second achievement
    achievement2 = {
        "achievementId": "ach-002",
        "userId": "user-123",
        "level": 2,
        "points": 50,
        "reason": "Second workout"
    }
    
    await apply_achievement(db_session, achievement2)
    await db_session.commit()
    
    # Verify points were incremented
    from sqlalchemy import select
    result = await db_session.execute(
        select(Leaderboard).where(Leaderboard.user_id == "user-123")
    )
    entry = result.scalar_one()
    
    assert entry.total_points == 150  # 100 + 50
    assert entry.rank == 1


@pytest.mark.asyncio
async def test_apply_achievement_ranks_computed(db_session: AsyncSession):
    """Test that ranks are computed correctly for multiple users."""
    # Create multiple users with different points
    achievements = [
        {
            "achievementId": f"ach-{i}",
            "userId": f"user-{i}",
            "level": 1,
            "points": (4 - i) * 50,  # user-1: 150, user-2: 100, user-3: 50
            "reason": "Test achievement"
        }
        for i in range(1, 4)
    ]
    
    for achievement in achievements:
        await apply_achievement(db_session, achievement)
        await db_session.commit()
    
    # Verify ranks
    from sqlalchemy import select
    result = await db_session.execute(
        select(Leaderboard).order_by(Leaderboard.rank)
    )
    entries = result.scalars().all()
    
    assert len(entries) == 3
    assert entries[0].user_id == "user-1"
    assert entries[0].total_points == 150
    assert entries[0].rank == 1
    
    assert entries[1].user_id == "user-2"
    assert entries[1].total_points == 100
    assert entries[1].rank == 2
    
    assert entries[2].user_id == "user-3"
    assert entries[2].total_points == 50
    assert entries[2].rank == 3


@pytest.mark.asyncio
async def test_apply_achievement_rank_recalculation(db_session: AsyncSession):
    """Test that ranks are recalculated when a lower-ranked user gains points."""
    # Create two users
    achievement1 = {
        "achievementId": "ach-001",
        "userId": "user-1",
        "level": 1,
        "points": 100,
        "reason": "First"
    }
    
    achievement2 = {
        "achievementId": "ach-002",
        "userId": "user-2",
        "level": 1,
        "points": 50,
        "reason": "First"
    }
    
    await apply_achievement(db_session, achievement1)
    await db_session.commit()
    
    await apply_achievement(db_session, achievement2)
    await db_session.commit()
    
    # user-1 should be rank 1, user-2 should be rank 2
    from sqlalchemy import select
    result = await db_session.execute(
        select(Leaderboard).order_by(Leaderboard.rank)
    )
    entries = result.scalars().all()
    
    assert entries[0].user_id == "user-1"
    assert entries[0].rank == 1
    assert entries[1].user_id == "user-2"
    assert entries[1].rank == 2
    
    # Now give user-2 more points to become #1
    achievement3 = {
        "achievementId": "ach-003",
        "userId": "user-2",
        "level": 2,
        "points": 100,  # Now user-2 has 150 total
        "reason": "Second"
    }
    
    await apply_achievement(db_session, achievement3)
    await db_session.commit()
    
    # Verify ranks were recalculated
    result = await db_session.execute(
        select(Leaderboard).order_by(Leaderboard.rank)
    )
    entries = result.scalars().all()
    
    assert entries[0].user_id == "user-2"
    assert entries[0].total_points == 150
    assert entries[0].rank == 1
    
    assert entries[1].user_id == "user-1"
    assert entries[1].total_points == 100
    assert entries[1].rank == 2
