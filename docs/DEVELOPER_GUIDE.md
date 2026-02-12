# Developer Guide

## Table of Contents
1. [Getting Started](#getting-started)
2. [Project Structure](#project-structure)
3. [Adding a New Microservice](#adding-a-new-microservice)
4. [Adding a New Event Type](#adding-a-new-event-type)
5. [Adding a New Consumer](#adding-a-new-consumer)
6. [Coding Standards](#coding-standards)
7. [Testing Guidelines](#testing-guidelines)
8. [Git Workflow](#git-workflow)

---

## Getting Started

### Prerequisites
- Python 3.11+
- Docker Desktop
- Node.js 18+ (for frontend)
- PostgreSQL 15+
- RabbitMQ 3.12+

### Setup Development Environment

```bash
# Clone repository
git clone <repository-url>
cd Event_Driven_Fitness_Platform_new

# Start all services
docker-compose up -d

# Verify services are running
docker-compose ps
```

### Access Services
- Frontend: http://localhost:3000
- Auth Service API: http://localhost:8012/docs
- Workout Service API: http://localhost:8010/docs
- Achievement Service API: http://localhost:8011/docs
- Leaderboard Service API: http://localhost:8020/docs
- Notification Service API: http://localhost:8030/docs
- RabbitMQ Management: http://localhost:15672 (admin/admin)

---

## Project Structure

```
Event_Driven_Fitness_Platform_new/
├── auth-service/              # Authentication microservice
│   ├── app/
│   │   ├── api.py            # API endpoints
│   │   ├── db.py             # Database configuration
│   │   ├── models.py         # SQLAlchemy models
│   │   └── auth.py           # JWT utilities
│   ├── alembic/              # Database migrations
│   ├── requirements.txt      # Python dependencies
│   └── Dockerfile            # Container definition
├── workout-ingest-service/   # Workout submission service
├── achievement-engine/       # Achievement processing
├── analytics-leaderboard-service/  # Leaderboard calculations
├── notification-service/     # Notifications & WebSocket
├── frontend/                 # React application
├── shared-resilience/        # Shared resilience patterns
├── contracts/                # Event schemas & OpenAPI specs
├── k8s/                      # Kubernetes manifests
└── docs/                     # Documentation
```

---

## Adding a New Microservice

### Step 1: Create Service Directory
```bash
mkdir new-service
cd new-service
```

### Step 2: Create Basic Structure
```
new-service/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app
│   ├── api.py               # API endpoints
│   ├── db.py                # Database config
│   ├── models.py            # SQLAlchemy models
│   └── events.py            # RabbitMQ events (if needed)
├── alembic/                 # Database migrations
├── requirements.txt
├── Dockerfile
└── README.md
```

### Step 3: Create `main.py`
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import router
from app.db import init_db

app = FastAPI(
    title="New Service",
    description="Description of new service",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.on_event("startup")
async def startup():
    await init_db()

@app.get("/health")
async def health():
    return {"status": "ok", "service": "new-service"}
```

### Step 4: Create Database Configuration
```python
# app/db.py
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv(
    "NEW_SERVICE_DB_URL",
    "postgresql+asyncpg://postgres:postgres@postgres-new-service:5432/newservicedb"
)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### Step 5: Add to Docker Compose
```yaml
# docker-compose.yml
new-service:
  build: ./new-service
  container_name: new-service
  ports:
    - "8015:8015"
  environment:
    - NEW_SERVICE_DB_URL=postgresql+asyncpg://postgres:postgres@postgres-new-service:5432/newservicedb
    - RABBITMQ_URL=amqp://admin:admin@rabbitmq:5672/
  depends_on:
    - postgres-new-service
    - rabbitmq
  networks:
    - fitness-network

postgres-new-service:
  image: postgres:15-alpine
  container_name: postgres-new-service
  environment:
    - POSTGRES_DB=newservicedb
    - POSTGRES_USER=postgres
    - POSTGRES_PASSWORD=postgres
  ports:
    - "5438:5432"
  volumes:
    - postgres-new-service-data:/var/lib/postgresql/data
  networks:
    - fitness-network
```

### Step 6: Add Circuit Breaker & Timeouts
```python
# Add to app/db.py
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
shared_resilience_path = project_root / "shared-resilience"
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from circuit_breaker import get_db_circuit_breaker, CircuitBreakerError
# ... (apply circuit breaker to get_session)
```

### Step 7: Add to Kubernetes
Create `k8s/services/new-service.yaml` following the pattern of other services.

---

## Adding a New Event Type

### Step 1: Define Event Schema
```json
// contracts/events/new-event.schema.json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "eventId": {"type": "string"},
    "eventType": {"type": "string", "enum": ["new.event.type"]},
    "timestamp": {"type": "string"},
    "data": {
      "type": "object",
      "properties": {
        // Define your event data structure
      }
    }
  },
  "required": ["eventId", "eventType", "timestamp", "data"]
}
```

### Step 2: Create Publisher Function
```python
# In service that publishes the event
from app.events import publish_new_event

async def publish_new_event(data: dict) -> str:
    """Publish new event to RabbitMQ."""
    event_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    
    event = {
        "eventId": event_id,
        "eventType": "new.event.type",
        "timestamp": timestamp,
        "data": data
    }
    
    # Publish to RabbitMQ
    # ... (use existing pattern)
    return event_id
```

### Step 3: Create Consumer
```python
# In service that consumes the event
async def setup_rabbitmq():
    # Declare queue
    queue = await channel.declare_queue(
        "new-event-queue",
        durable=True,
        arguments={
            "x-dead-letter-exchange": DLX_NAME,
            "x-dead-letter-routing-key": "new.event.type"
        }
    )
    
    # Bind to exchange
    await queue.bind(exchange, routing_key="new.event.type")
    
    return queue

async def consume_new_events():
    # Consume from queue
    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            # Process message
            await process_message(message)
            await message.ack()
```

---

## Adding a New Consumer

### Step 1: Create Consumer Module
```python
# app/consumer.py
from aio_pika import connect_robust
from app.logic import process_event

async def consume_events():
    connection = await connect_robust(RABBITMQ_URL)
    channel = await connection.channel()
    
    # Declare queue
    queue = await channel.declare_queue("my-queue", durable=True)
    
    # Bind to exchange
    exchange = await channel.declare_exchange("fitness-events", ExchangeType.TOPIC)
    await queue.bind(exchange, routing_key="workout.recorded")
    
    # Consume
    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            try:
                await process_event(message)
                await message.ack()
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                await message.nack(requeue=True)
```

### Step 2: Start Consumer in main.py
```python
# main.py
@app.on_event("startup")
async def startup():
    await init_db()
    # Start consumer as background task
    asyncio.create_task(consume_events())
```

---

## Coding Standards

### Python
- Use type hints for all functions
- Follow PEP 8 style guide
- Use async/await for I/O operations
- Use Pydantic models for request/response validation
- Log using `loguru` logger
- Add docstrings to all functions

### FastAPI
- Use dependency injection for database sessions
- Use Pydantic models for validation
- Add OpenAPI tags and descriptions
- Include error responses in OpenAPI docs

### Database
- Use Alembic for migrations
- Never use raw SQL (use SQLAlchemy ORM)
- Use async sessions
- Implement idempotency for event processing

### Events
- Always include `eventId`, `eventType`, `timestamp`, `data`
- Use routing keys for event types
- Implement DLQ for failed messages
- Use circuit breaker for RabbitMQ operations

---

## Testing Guidelines

### Unit Tests
- Test business logic in isolation
- Mock external dependencies
- Use pytest fixtures
- Aim for >80% code coverage

### Integration Tests
- Test API endpoints
- Test database operations
- Test event publishing/consuming
- Use test database

### E2E Tests
- Test complete user journeys
- Test event flows across services
- Use real services (Docker Compose)

### Running Tests
```bash
# Unit tests
pytest tests/

# Integration tests
pytest tests/test_api.py

# E2E tests
pytest tests/e2e/
```

---

## Git Workflow

### Branching Strategy
- `main`: Production-ready code
- `develop`: Integration branch
- `feature/*`: New features
- `bugfix/*`: Bug fixes
- `hotfix/*`: Urgent production fixes

### Commit Messages
```
feat: Add new workout type
fix: Resolve database connection timeout
docs: Update API documentation
refactor: Simplify event processing
test: Add E2E test for user journey
```

### Pull Request Process
1. Create feature branch
2. Make changes
3. Write tests
4. Update documentation
5. Create PR
6. Code review
7. Merge to develop
8. Deploy to staging
9. Merge to main

---

## Common Tasks

### Run Service Locally
```bash
cd service-name
python -m uvicorn main:app --reload --port 8010
```

### Run Database Migrations
```bash
cd service-name
alembic upgrade head
```

### View Logs
```bash
docker-compose logs -f service-name
```

### Access Database
```bash
docker exec -it postgres-service psql -U postgres -d servicedb
```

### Access RabbitMQ Management
```bash
# Browser: http://localhost:15672
# Username: admin
# Password: admin
```

---

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [RabbitMQ Tutorials](https://www.rabbitmq.com/getstarted.html)
- [Pytest Documentation](https://docs.pytest.org/)

