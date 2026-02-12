"""Database models for analytics and leaderboard."""
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Leaderboard(Base):
    """Leaderboard model."""
    __tablename__ = "leaderboard"

    user_id = Column(String, primary_key=True)
    total_points = Column(Integer, default=0, nullable=False)
    rank = Column(Integer, nullable=True)
    event_id = Column(String(255), index=True, nullable=True)  # NULL = global leaderboard
    team_id = Column(String(255), index=True, nullable=True)  # For team leaderboards
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ProcessedEvents(Base):
    """Processed events model for idempotency."""
    __tablename__ = "processed_events"

    event_id = Column(String, primary_key=True)
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
