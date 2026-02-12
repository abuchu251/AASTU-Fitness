from sqlalchemy import Column, String, Integer, DateTime, func, Boolean
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Achievement(Base):
    __tablename__ = "achievements"

    achievement_id = Column(String, primary_key=True)  # uuid
    user_id = Column(String, index=True, nullable=False)
    event_id = Column(String(255), index=True, nullable=True)  # Optional: link to event
    type = Column(String, nullable=False)  # e.g., "5k_first_run"
    level = Column(String, nullable=False)  # silver/gold/etc
    points = Column(Integer, default=0)
    reason = Column(String, nullable=True)
    is_provisional = Column(Boolean, default=False, nullable=False)  # Provisional until HR validates
    validated_at = Column(DateTime(timezone=True), nullable=True)  # When HR validated (if provisional)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ProcessedEvent(Base):
    __tablename__ = "processed_events"

    event_id = Column(String, primary_key=True)
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
