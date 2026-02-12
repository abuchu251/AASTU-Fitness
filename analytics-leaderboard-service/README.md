# Analytics Leaderboard Service

A microservice for processing achievement events and maintaining a real-time leaderboard. This service consumes achievement events from Redis streams, updates user leaderboard rankings, and provides a REST API for querying top users.

## Purpose

The Analytics Leaderboard Service:
- Processes achievement events from Redis streams (`achievements` stream)
- Maintains a leaderboard with user rankings based on total points
- Provides REST API endpoints to query top users
- Ensures idempotent event processing to prevent duplicate updates
- Handles failed events by routing them to a Dead Letter Queue (DLQ)

## Environment Variables

Copy `.env.example` to `.env` and configure the following variables:

```bash
LEADERBOARD_DB_URL=postgresql+asyncpg://postgres:postgres@postgres-leaderboard:5432/leaderboarddb
REDIS_URL=redis://redis:6379/0
SERVICE_PORT=8020
ANALYTICS_GROUP=analytics-group
CONSUMER_NAME=analytics-worker-1
DLQ_STREAM=achievements-dlq
MAX_RETRIES=5
```

### Environment Variables Description

- `LEADERBOARD_DB_URL`: PostgreSQL connection string for the leaderboard database
- `REDIS_URL`: Redis connection URL
- `SERVICE_PORT`: Port on which the FastAPI service runs (default: 8020)
- `ANALYTICS_GROUP`: Redis consumer group name for stream processing
- `CONSUMER_NAME`: Unique name for this consumer instance
- `DLQ_STREAM`: Redis stream name for dead letter queue (failed events)
- `MAX_RETRIES`: Maximum number of retry attempts for transient database errors

## Running Locally with Docker Compose

### Prerequisites

- Docker and Docker Compose installed
- Python 3.11+ (for local development)

### Setup

1. **Create a `docker-compose.yml` file** (example):

```yaml
version: '3.8'

services:
  postgres-leaderboard:
    image: postgres:15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: leaderboarddb
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

2. **Start services**:

```bash
docker-compose up -d
```

3. **Install dependencies**:

```bash
pip install -r requirements.txt
```

4. **Initialize the database**:

```python
# Run in Python REPL or script
from app.db import init_db
import asyncio

asyncio.run(init_db())
```

Or use Alembic migrations:

```bash
alembic upgrade head
```

5. **Run the service**:

```bash
uvicorn main:app --port 8020 --reload
```

The service will be available at `http://localhost:8020`

## Inspecting Redis Streams

Use `redis-cli` to inspect streams and consumer groups:

### Connect to Redis

```bash
docker exec -it <redis-container-name> redis-cli
# Or if running locally:
redis-cli
```

### View Stream Messages

```bash
# View all messages in achievements stream
XREAD STREAMS achievements 0

# View messages from a specific ID
XREAD STREAMS achievements 1234567890-0

# View last 10 messages
XREVRANGE achievements + - COUNT 10
```

### Inspect Consumer Groups

```bash
# List all consumer groups
XINFO GROUPS achievements

# View pending messages for a consumer group
XPENDING achievements analytics-group

# View consumer info
XINFO CONSUMERS achievements analytics-group
```

### View DLQ Messages

```bash
# View messages in dead letter queue
XREAD STREAMS achievements-dlq 0

# Count messages in DLQ
XLEN achievements-dlq
```

### Create Consumer Group (if needed)

```bash
XGROUP CREATE achievements analytics-group $ MKSTREAM
```

## Running Tests

### Prerequisites

Install test dependencies:

```bash
pip install -r requirements.txt
# Note: aiosqlite may be needed for in-memory SQLite tests
pip install aiosqlite
```

### Run All Tests

```bash
pytest
```

### Run Specific Test Files

```bash
# Test business logic
pytest tests/test_logic.py

# Test API endpoints
pytest tests/test_api.py
```

### Run with Verbose Output

```bash
pytest -v
```

### Run with Coverage

```bash
pytest --cov=app --cov-report=html
```

## API Endpoints

### Health Check

```bash
GET /health
```

Returns:
```json
{
  "status": "ok",
  "service": "analytics-leaderboard"
}
```

### Get Top Leaderboard

```bash
GET /api/v1/leaderboard/top?n=10
```

Parameters:
- `n` (optional): Number of top users to return (default: 10, max: 100)

Returns:
```json
[
  {
    "user_id": "user-123",
    "total_points": 500,
    "rank": 1
  },
  {
    "user_id": "user-456",
    "total_points": 300,
    "rank": 2
  }
]
```

## Idempotency

The service ensures idempotent event processing:

- **Event ID Tracking**: Each event is tracked in the `processed_events` table
- **Duplicate Prevention**: Before processing, the service checks if an event has already been processed
- **Graceful Handling**: If an event is already processed, it's skipped and acknowledged
- **Race Condition Protection**: Uses database unique constraints to handle concurrent processing

### How It Works

1. Event arrives from Redis stream
2. Service checks `processed_events` table for event ID
3. If not found, processes the event and marks it as processed
4. If found, skips processing and acknowledges the message

## Dead Letter Queue (DLQ)

Failed events are routed to a Dead Letter Queue after exhausting retries:

### When Events Go to DLQ

- **Transient DB Errors**: After `MAX_RETRIES` attempts with exponential backoff
- **Permanent Failures**: Non-retryable errors are immediately sent to DLQ
- **Processing Timeouts**: Events that cannot be processed within reasonable time

### DLQ Message Format

```json
{
  "original_message": {
    "eventId": "evt-123",
    "eventType": "achievement.unlocked",
    "data": {...}
  },
  "error": "Database connection timeout",
  "retries_exhausted": true
}
```

### Monitoring DLQ

```bash
# Check DLQ size
redis-cli XLEN achievements-dlq

# View DLQ messages
redis-cli XREAD STREAMS achievements-dlq 0
```

### Processing DLQ Messages

DLQ messages should be:
1. Investigated to understand the failure
2. Fixed (if possible) and reprocessed
3. Manually handled for permanent failures

## Database Migrations

### Create a New Migration

```bash
alembic revision --autogenerate -m "description"
```

### Apply Migrations

```bash
alembic upgrade head
```

### Rollback Migration

```bash
alembic downgrade -1
```

## Architecture

- **FastAPI**: REST API framework
- **SQLAlchemy (Async)**: Database ORM with async support
- **Redis Streams**: Event streaming and consumer groups
- **PostgreSQL**: Persistent storage for leaderboard and processed events
- **Alembic**: Database migrations

## Development

### Project Structure

```
analytics-leaderboard-service/
├── app/
│   ├── __init__.py
│   ├── api.py              # FastAPI routes
│   ├── consumer.py         # Redis stream consumer
│   ├── db.py              # Database connection
│   ├── events.py          # Event publishing utilities
│   ├── idempotency.py     # Idempotency handling
│   ├── logic.py           # Business logic
│   ├── models.py          # SQLAlchemy models
│   └── utils.py           # Utility functions
├── alembic/               # Database migrations
├── tests/                 # Test files
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
└── Dockerfile            # Container definition
```

## Troubleshooting

### Service Won't Start

- Check database connection: Verify `LEADERBOARD_DB_URL` is correct
- Check Redis connection: Verify `REDIS_URL` is accessible
- Check port availability: Ensure port 8020 is not in use

### Events Not Processing

- Verify consumer group exists: `XINFO GROUPS achievements`
- Check pending messages: `XPENDING achievements analytics-group`
- Review logs for errors

### Database Connection Issues

- Verify PostgreSQL is running: `docker ps`
- Check connection string format
- Ensure database exists: `psql -U postgres -l`

## License

[Your License Here]
