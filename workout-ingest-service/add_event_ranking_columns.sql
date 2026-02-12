-- Migration script to add event_category and ranking fields
-- Run this manually when services are up:
-- docker-compose exec postgres psql -U postgres -d workout_ingest -f /path/to/add_event_ranking_columns.sql

-- Add event_category column to events table
ALTER TABLE events ADD COLUMN IF NOT EXISTS event_category VARCHAR(20) DEFAULT 'challenge';
CREATE INDEX IF NOT EXISTS ix_events_event_category ON events(event_category);

-- Add ranking fields to event_participants table
ALTER TABLE event_participants ADD COLUMN IF NOT EXISTS position INTEGER;
ALTER TABLE event_participants ADD COLUMN IF NOT EXISTS points INTEGER;
ALTER TABLE event_participants ADD COLUMN IF NOT EXISTS ranked_at TIMESTAMP WITH TIME ZONE;

