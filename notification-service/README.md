# Notification Service

A microservice for processing and sending notifications through multiple channels (email, SMS, push, in-app). This service consumes notification events from Redis streams and handles delivery through various notification channels.

## Purpose

The Notification Service:
- Processes notification events from Redis streams (`workouts` and `achievements` streams)
- Supports multiple notification channels: email, SMS, push notifications, and in-app notifications
- Maintains notification history and status tracking in PostgreSQL
- Ensures idempotent event processing to prevent duplicate notifications
- Handles failed notifications by routing them to a Dead Letter Queue (DLQ)
- Provides REST API for querying notifications and sending test notifications

## Environment Variables

Copy `.env.example` to `.env` and configure the following variables:

```bash
NOTIFICATION_DB_URL=postgresql+asyncpg://postgres:postgres@postgres-notification:5432/notificationdb
REDIS_URL=redis://redis:6379/0
SERVICE_PORT=8030
NOTIFY_GROUP=notify-group
CONSUMER_NAME=notify-worker-1
DLQ_STREAM=notifications-dlq
MAX_RETRIES=5
EMAIL_FROM=no-reply@example.com
```

### Environment Variables Description

- `NOTIFICATION_DB_URL`: PostgreSQL connection string for the notification database
- `REDIS_URL`: Redis connection URL
- `SERVICE_PORT`: Port on which the FastAPI service runs (default: 8030)
- `NOTIFY_GROUP`: Redis consumer group name for stream processing
- `CONSUMER_NAME`: Unique name for this consumer instance
- `DLQ_STREAM`: Redis stream name for dead letter queue (failed notifications)
- `MAX_RETRIES`: Maximum number of retry attempts for transient database errors
- `EMAIL_FROM`: Default email address for sending emails

## Running Locally

### Prerequisites

- Docker and Docker Compose installed
- Python 3.11+ (for local development)

### Quick Start Steps

1. **Start infrastructure services**:

```bash
docker compose up -d redis postgres-notification
```

This starts:
- Redis on port 6379
- PostgreSQL for notifications on port 5433 (or configured port)

2. **Install Python dependencies**:

```bash
pip install -r requirements.txt
```

3. **Initialize the database (dev shortcut)**:

```bash
python -c "import asyncio; from app.db import init_db; asyncio.run(init_db())"
```

Or use Alembic migrations:

```bash
alembic upgrade head
```

4. **Start the service**:

```bash
uvicorn main:app --reload --port 8030
```

The service will be available at `http://localhost:8030`. The consumer will automatically start and begin processing messages from Redis streams.

5. **Publish test events** (manually or via workout-ingest / achievement-engine):

```bash
# Publish a workout event
redis-cli XADD workouts * payload '{"eventId":"evt-workout-001","eventType":"workout.recorded","timestamp":"2024-01-01T00:00:00Z","data":{"workoutId":"W1","userId":"U1","type":"running","distance":5.2}}'

# Publish an achievement event
redis-cli XADD achievements * payload '{"eventId":"evt-ach-001","eventType":"achievement.unlocked","timestamp":"2024-01-01T00:00:00Z","data":{"achievementId":"A1","userId":"U1","level":"silver","points":50,"reason":"First 5k"}}'
```

6. **Inspect notifications**:

You can check notifications in two ways:

- **Via API**:
```bash
curl http://localhost:8030/api/v1/notifications/U1
```

- **Directly in PostgreSQL**:
```bash
docker exec -it <postgres-container> psql -U postgres -d notificationdb -c "SELECT * FROM notifications WHERE user_id = 'U1';"
```

7. **Inspect DLQ (Dead Letter Queue)**:

```bash
redis-cli XRANGE notifications-dlq - +
```

This shows all messages in the dead letter queue that failed processing after exhausting retries.

## Consumer

The consumer is **automatically started** when you run the FastAPI application via `main.py`. The consumer:

- Connects to Redis on startup
- Creates consumer groups for `workouts` and `achievements` streams
- Reads messages from both streams using `XREADGROUP`
- Processes notifications and sends them through appropriate channels
- Handles idempotency and retries
- Routes failed messages to DLQ after exhausting retries

The consumer runs as a background task managed by FastAPI's lifespan events. No separate command is needed to start it.

## Sending Test Notifications

You can send test notifications via the API endpoint for demos and testing:

### Using curl

```bash
curl -X POST "http://localhost:8030/api/v1/notifications/send-test/user-123" \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "test_event",
    "payload": {
      "message": "This is a test notification",
      "subject": "Test Subject"
    },
    "channel": "console"
  }'
```

### Using Python requests

```python
import requests

response = requests.post(
    "http://localhost:8030/api/v1/notifications/send-test/user-123",
    json={
        "event_type": "test_event",
        "payload": {
            "message": "This is a test notification",
            "subject": "Test Subject"
        },
        "channel": "console"  # or "email" if userEmail is in payload
    }
)
print(response.json())
```

### Response

```json
{
  "message": "Test notification created and sent",
  "notification_id": "abc123...",
  "status": "sent",
  "channel": "console"
}
```

## Inspecting DLQ and Streams

Use `redis-cli` to inspect streams and consumer groups:

### Connect to Redis

```bash
docker exec -it <redis-container-name> redis-cli
# Or if running locally:
redis-cli
```

### View Stream Messages

```bash
# View all messages in workouts stream
XREAD STREAMS workouts 0

# View all messages in achievements stream
XREAD STREAMS achievements 0

# View messages from a specific ID
XREAD STREAMS workouts 1234567890-0

# View last 10 messages
XREVRANGE workouts + - COUNT 10
```

### Inspect Consumer Groups

```bash
# List all consumer groups for a stream
XINFO GROUPS workouts
XINFO GROUPS achievements

# View pending messages for a consumer group
XPENDING workouts notify-group
XPENDING achievements notify-group

# View consumer info
XINFO CONSUMERS workouts notify-group
XINFO CONSUMERS achievements notify-group
```

### View DLQ Messages

```bash
# View messages in dead letter queue
XREAD STREAMS notifications-dlq 0

# Count messages in DLQ
XLEN notifications-dlq

# View last DLQ message
XREVRANGE notifications-dlq + - COUNT 1
```

### Create Consumer Group (if needed)

```bash
XGROUP CREATE workouts notify-group $ MKSTREAM
XGROUP CREATE achievements notify-group $ MKSTREAM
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
# Test API endpoints
pytest tests/test_api.py

# Test consumer functionality
pytest tests/test_consumer.py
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
  "service": "notification-service"
}
```

### Get User Notifications

```bash
GET /api/v1/notifications/{user_id}?status=sent&limit=50
```

Parameters:
- `user_id` (path): User ID to get notifications for
- `status` (query, optional): Filter by status (pending, sent, failed)
- `limit` (query, optional): Maximum number of notifications to return (default: 50, max: 100)

Returns:
```json
[
  {
    "id": 1,
    "notification_id": "abc123...",
    "event_type": "workout.recorded",
    "channel": "console",
    "status": "sent",
    "created_at": "2024-01-01T00:00:00Z",
    "payload": {...}
  }
]
```

### Send Test Notification

```bash
POST /api/v1/notifications/send-test/{user_id}
```

Body:
```json
{
  "event_type": "test_event",
  "payload": {
    "message": "Test notification",
    "subject": "Test Subject"
  },
  "channel": "console"
}
```

## Notification Channels

The service supports pluggable notification channels defined in `app/channels.py`:

### Console Channel

- Logs notifications to console using loguru
- Useful for development and debugging
- Always available, no external dependencies

### Email Channel

- **Current Implementation**: Placeholder that logs email details
- **Production Integration**: Should be replaced with a real email provider:
  - **SendGrid**: Popular transactional email service
  - **AWS SES**: Amazon Simple Email Service
  - **Mailgun**: Email API service
  - **SMTP**: Direct SMTP using `aiosmtplib` (included in requirements)

To integrate a real email provider:

1. Update `app/channels.py` → `send_email()` function
2. Add provider-specific configuration to `.env`
3. Install provider SDK if needed
4. Update tests to mock the provider

Example integration structure:
```python
async def send_email(notification: dict, smtp_config: dict = None) -> bool:
    # Replace with actual email provider implementation
    # e.g., using SendGrid, AWS SES, or aiosmtplib
    pass
```

### Adding New Channels

To add a new channel (e.g., SMS, Push):

1. Implement channel function in `app/channels.py`:
   ```python
   async def send_sms(notification: dict) -> bool:
       # Implementation
       pass
   ```

2. Add to `CHANNELS` mapping:
   ```python
   CHANNELS = {
       "console": send_console,
       "email": send_email,
       "sms": send_sms,  # New channel
   }
   ```

3. Update `app/logic.py` → `send_and_update()` if channel needs special handling

## Production Email Provider Integration

For production deployments, replace the placeholder email implementation:

### Using SendGrid

```python
import sendgrid
from sendgrid.helpers.mail import Mail

async def send_email(notification: dict, smtp_config: dict = None) -> bool:
    sg = sendgrid.SendGridAPIClient(api_key=os.getenv("SENDGRID_API_KEY"))
    message = Mail(
        from_email=EMAIL_FROM,
        to_emails=notification["payload"]["to"],
        subject=notification["payload"]["subject"],
        plain_text_content=notification["payload"]["body"]
    )
    response = sg.send(message)
    return response.status_code == 202
```

### Using AWS SES

```python
import boto3

async def send_email(notification: dict, smtp_config: dict = None) -> bool:
    ses_client = boto3.client('ses', region_name=os.getenv("AWS_REGION"))
    response = ses_client.send_email(
        Source=EMAIL_FROM,
        Destination={'ToAddresses': [notification["payload"]["to"]]},
        Message={
            'Subject': {'Data': notification["payload"]["subject"]},
            'Body': {'Text': {'Data': notification["payload"]["body"]}}
        }
    )
    return response['ResponseMetadata']['HTTPStatusCode'] == 200
```

### Using aiosmtplib (SMTP)

```python
import aiosmtplib

async def send_email(notification: dict, smtp_config: dict = None) -> bool:
    smtp_config = smtp_config or {
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "username": os.getenv("SMTP_USERNAME"),
        "password": os.getenv("SMTP_PASSWORD"),
        "use_tls": True
    }
    
    message = f"Subject: {notification['payload']['subject']}\n\n{notification['payload']['body']}"
    
    await aiosmtplib.send(
        hostname=smtp_config["host"],
        port=smtp_config["port"],
        username=smtp_config["username"],
        password=smtp_config["password"],
        use_tls=smtp_config["use_tls"],
        sender=EMAIL_FROM,
        recipients=[notification["payload"]["to"]],
        message=message
    )
    return True
```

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
- **PostgreSQL**: Persistent storage for notifications and processed events
- **Alembic**: Database migrations
- **Loguru**: Structured logging
- **Tenacity**: Retry logic with exponential backoff

## Project Structure

```
notification-service/
├── app/
│   ├── __init__.py
│   ├── api.py              # FastAPI routes
│   ├── channels.py          # Notification channel implementations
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

- Check database connection: Verify `NOTIFICATION_DB_URL` is correct
- Check Redis connection: Verify `REDIS_URL` is accessible
- Check port availability: Ensure port 8030 is not in use

### Notifications Not Processing

- Verify consumer group exists: `XINFO GROUPS workouts`
- Check pending messages: `XPENDING workouts notify-group`
- Review logs for errors

### Database Connection Issues

- Verify PostgreSQL is running: `docker ps`
- Check connection string format
- Ensure database exists: `psql -U postgres -l`

## License

[Your License Here]
