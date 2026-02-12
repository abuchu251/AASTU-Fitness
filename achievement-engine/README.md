# Achievement Engine Service

Event-driven microservice that processes workout events from Redis Streams and unlocks achievements for users based on their workout activity.

## Purpose

The Achievement Engine Service:
- Consumes `workout.recorded` events from Redis Streams
- Evaluates workout data against achievement rules (e.g., first 5km run)
- Unlocks achievements and persists them to the database
- Publishes `achievement.unlocked` events to Redis Streams
- Ensures idempotent processing to prevent duplicate achievements
- Handles failed messages via Dead Letter Queue (DLQ)

## Environment Variables

Required environment variables (see `.env.example` for template):

- `ACHIEVEMENT_DB_URL`: PostgreSQL connection string (e.g., `postgresql+asyncpg://user:pass@host:5432/dbname`)
- `REDIS_URL`: Redis connection URL (e.g., `redis://redis:6379/0`)
- `SERVICE_PORT`: Service port (default: 8010)
- `ACHIEVEMENT_GROUP`: Redis consumer group name (default: `achievement-group`)
- `CONSUMER_NAME`: Consumer worker name (default: `achievement-worker-1`)
- `MAX_RETRIES`: Maximum retry attempts for failed messages (default: 5)
- `DLQ_STREAM`: Dead Letter Queue stream name (default: `workouts-dlq`)

Copy `.env.example` to `.env` and configure these values for your environment.

## Running Locally

### 1) Start Infrastructure

Start Redis and PostgreSQL using Docker Compose:

```bash
docker compose up -d redis postgres-achievement
```

### 2) Initialize Database (Temporary Dev Shortcut)

Initialize database tables (for development only; use Alembic migrations in production):

```bash
python -c "import asyncio; from app.db import init_db; asyncio.run(init_db())"
```

### 3) Start Service Locally

```bash
uvicorn main:app --reload --port 8010
```

The service will be available at `http://localhost:8010`.

### 4) Verify Setup

Check the health endpoint:

```bash
curl http://localhost:8010/health
```

Inspect Redis streams:

```bash
# Check stream info
redis-cli XINFO STREAM workouts

# Read from consumer group
redis-cli XREAD GROUP achievement-group consumer1 STREAMS workouts 0
```

### 5) Test: Publish a Workout Event

To test the service, you can either:

**Option A:** Use the workout-ingest service to create an event

**Option B:** Manually publish a test event using redis-cli:

```bash
redis-cli XADD workouts * payload '{"eventId":"test-123","eventType":"workout.recorded","timestamp":"2024-01-01T12:00:00Z","data":{"workoutId":"W1","userId":"U1","type":"running","distance":5.2,"duration":30,"calories":300}}'
```

The payload should match the System Design Document (SDD) event schema.

### 6) Monitor Results

Watch service logs for achievement processing:

```bash
# Logs will show achievement unlocks and event processing
```

Check the achievements table in PostgreSQL:

```bash
psql -h localhost -U achievement_user -d achievement_db

# Query achievements
SELECT * FROM achievements;

# Query processed events
SELECT * FROM processed_events;
```

## Consumer Background Task

The consumer runs automatically as a background task when the service starts. It is started in the `startup` event handler in `main.py` and will:

- Connect to Redis
- Create/verify the consumer group
- Continuously read and process workout events from the `workouts` stream
- Process achievements and publish events
- Handle graceful shutdown on service termination

The consumer task is automatically cancelled and cleaned up during service shutdown.

## Alembic Migrations

### Create a New Migration

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "add_new_table"

# Create empty migration file
alembic revision -m "manual_migration"
```

### Apply Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade <revision>

# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision>
```

### Check Migration Status

```bash
alembic current
alembic history
```

## Testing

Run tests with pytest:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_logic.py

# Run with coverage
pytest --cov=app --cov-report=html
```

## Idempotency and Dead Letter Queue

### Idempotency

The service ensures idempotent processing by:
- Checking `processed_events` table before processing each event
- Using the event's `eventId` as a unique identifier
- Skipping already processed events and acknowledging them immediately
- Preventing duplicate achievement unlocks

### Dead Letter Queue (DLQ)

When message processing fails after all retry attempts:
- The original message payload and error details are written to the DLQ stream
- The original message is acknowledged to prevent reprocessing
- DLQ messages can be inspected and manually reprocessed if needed
- DLQ stream name is configurable via `DLQ_STREAM` environment variable

DLQ message format:
```json
{
  "original_payload": "...",
  "error": "error message",
  "error_type": "ExceptionType",
  "original_msg_id": "...",
  "stream": "workouts",
  "consumer_group": "achievement-group"
}
```

## API Endpoints

- `GET /health` - Health check endpoint
- `GET /achievements/{user_id}` - Get all achievements for a user

## Architecture

- **FastAPI**: Web framework for API endpoints
- **SQLAlchemy (async)**: Database ORM with async support
- **Redis Streams**: Message broker for event consumption
- **Alembic**: Database migration tool
- **Tenacity**: Retry logic with exponential backoff
- **Loguru**: Structured logging

## Design Decisions

Important architectural patterns and design decisions encoded in the codebase:

### Consumer Group Configuration

- **Consumer group name**: Uses `ACHIEVEMENT_GROUP` environment variable
- Allows multiple consumer instances to share workload via Redis consumer groups
- Enables horizontal scaling and load distribution
- Default: `achievement-group` (configurable per environment)

### Idempotency Pattern

- **Implementation**: `processed_events` table stores `eventId` as primary key
- **Requirement**: All services must check `is_processed(session, eventId)` before processing any event
- **Behavior**: 
  - If event already processed: skip processing and acknowledge message immediately
  - If event not processed: process normally and mark as processed atomically
- **Purpose**: Prevents duplicate processing and ensures exactly-once semantics

### Dead Letter Queue (DLQ)

- **Configuration**: `DLQ_STREAM` environment variable specifies DLQ stream name
- **Usage**: Failed messages (after all retries exhausted) are written to DLQ
- **Format**: DLQ messages contain original payload + error metadata
- **Purpose**: Enables manual inspection and reprocessing of failed events
- **Default**: `workouts-dlq` (configurable per environment)

### Event Schema

All events follow a consistent schema matching the System Design Document (SDD):

```json
{
  "eventId": "uuid-string",
  "eventType": "event.type.name",
  "timestamp": "ISO8601-UTC-string",
  "data": {
    // Event-specific payload
  }
}
```

- **eventId**: Unique identifier (UUID) for the event
- **eventType**: Type of event (e.g., `workout.recorded`, `achievement.unlocked`)
- **timestamp**: ISO 8601 UTC timestamp
- **data**: Event-specific payload containing the actual event data

### Data Ownership Principle

- **Minimal payload**: Keep event payloads minimal; include only necessary data
- **Service ownership**: Each service persists only data it owns and manages
- **Avoid duplication**: Don't duplicate data that other services own
- **Example**: Achievement service stores achievement data, not full workout details

These design decisions ensure:
- **Scalability**: Multiple consumers can process events in parallel
- **Reliability**: Idempotency prevents duplicate processing
- **Observability**: DLQ enables failure analysis and recovery
- **Consistency**: Standard event schema across all services
- **Maintainability**: Clear data ownership boundaries
