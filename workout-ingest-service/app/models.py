from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ForeignKey, func, JSON, Boolean
from sqlalchemy.orm import relationship
from .db import Base


class Workout(Base):
    __tablename__ = "workouts"

    workout_id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    type = Column(String)
    
    # Final/completed values (filled when workout is finished)
    duration = Column(Integer, nullable=True)  # Final duration in minutes
    distance = Column(Float, nullable=True)  # Final distance in km
    calories = Column(Float, nullable=True)  # Final calories burned
    
    # Target/goal fields (set when creating workout)
    target_distance = Column(Float, nullable=True)  # Target distance in km
    target_duration = Column(Integer, nullable=True)  # Target duration in minutes
    target_calories = Column(Float, nullable=True)  # Target calories
    target_date = Column(DateTime(timezone=True), nullable=True)  # When user plans to do it
    
    # Progress tracking fields (updated during workout)
    current_distance = Column(Float, nullable=True)  # Current distance covered
    current_calories = Column(Float, nullable=True)  # Current calories burned
    
    # Notes/description
    notes = Column(Text, nullable=True)  # Workout description or notes
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Status: 'planned', 'in_progress', 'completed' (new workflow)
    # Also supports: 'pending', 'approved', 'rejected' (for old approval workflow)
    status = Column(String(20), default='planned', index=True)
    category = Column(String(20), default='personal', index=True)  # 'personal' or 'challenge'
    event_id = Column(String(255), index=True, nullable=True)  # Link to event/challenge
    approved_by = Column(String(255), nullable=True)  # HR admin user_id (legacy)
    approved_at = Column(DateTime(timezone=True), nullable=True)  # Legacy
    rejection_reason = Column(Text, nullable=True)  # Legacy


class Event(Base):
    __tablename__ = "events"

    event_id = Column(String(255), primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_by = Column(String(255), index=True, nullable=True)  # HR admin user_id
    start_date = Column(DateTime(timezone=True), nullable=True)
    end_date = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default='draft', index=True)  # 'draft', 'active', 'completed', 'cancelled'
    type = Column(String(20), default='individual')  # 'individual', 'team', 'both'
    event_category = Column(String(20), default='challenge', index=True)  # 'event' (competition) or 'challenge' (company challenge)
    rules = Column(JSON, nullable=True)  # Achievement rules, scoring, auto-approval thresholds, etc.
    auto_approval_enabled = Column(Boolean, default=False, nullable=False)  # Enable auto-approval for qualifying workouts
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    participants = relationship("EventParticipant", back_populates="event", cascade="all, delete-orphan")
    teams = relationship("Team", back_populates="event", cascade="all, delete-orphan")


class Team(Base):
    __tablename__ = "teams"

    team_id = Column(String(255), primary_key=True)
    event_id = Column(String(255), ForeignKey('events.event_id', ondelete='CASCADE'), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    event = relationship("Event", back_populates="teams")
    participants = relationship("EventParticipant", back_populates="team")


class EventParticipant(Base):
    __tablename__ = "event_participants"

    participant_id = Column(String(255), primary_key=True)
    event_id = Column(String(255), ForeignKey('events.event_id', ondelete='CASCADE'), index=True, nullable=False)
    user_id = Column(String(255), index=True, nullable=False)
    team_id = Column(String(255), ForeignKey('teams.team_id', ondelete='SET NULL'), index=True, nullable=True)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String(20), default='active')  # 'active', 'withdrawn'
    # Ranking fields for competitive events
    position = Column(Integer, nullable=True)  # 1-10 for top participants (1st, 2nd, 3rd, etc.)
    points = Column(Integer, nullable=True)  # Points awarded: 1st=10, 2nd=9, ..., 10th=1
    ranked_at = Column(DateTime(timezone=True), nullable=True)  # When HR admin ranked this participant

    # Relationships
    event = relationship("Event", back_populates="participants")
    team = relationship("Team", back_populates="participants")