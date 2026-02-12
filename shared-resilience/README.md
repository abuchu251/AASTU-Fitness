# Shared Resilience Module

This module provides comprehensive resilience patterns for all microservices in the Event-Driven Fitness Platform.

## Features

### 1. Circuit Breaker
Prevents cascading failures by opening the circuit when a service experiences repeated failures.

**Usage:**
```python
from shared_resilience.circuit_breaker import get_db_circuit_breaker, CircuitBreakerError

breaker = get_db_circuit_breaker()
try:
    result = await breaker.call_async(database_operation)
except CircuitBreakerError as e:
    logger.error(f"Circuit is open: {e}")
```

**Configuration:**
- `CIRCUIT_BREAKER_FAILURE_THRESHOLD`: Failures before opening (default: 5)
- `CIRCUIT_BREAKER_RECOVERY_TIMEOUT`: Seconds before recovery (default: 30)

---

### 2. Rate Limiting
Protects services from abuse by limiting requests per time period.

**Usage:**
```python
from shared_resilience.rate_limiter import rate_limit_middleware

app.add_middleware(
    rate_limit_middleware(
        requests_per_minute=60,
        requests_per_hour=1000,
        requests_per_day=10000
    )
)
```

**Configuration:**
- `RATE_LIMIT_PER_MINUTE`: Requests per minute (default: 60)

---

### 3. Timeouts
Prevents hanging requests by enforcing time limits.

**Database:**
- Query timeout: 10 seconds
- Connection timeout: 5 seconds

**RabbitMQ:**
- Connection timeout: 5 seconds
- Publish timeout: 5 seconds

**HTTP:**
- Request timeout: 30 seconds (configurable)

---

### 4. Bulkhead Pattern
Isolates resources to prevent cascading failures.

**Usage:**
```python
from shared_resilience.bulkhead import bulkhead

@bulkhead('database', max_workers=5, max_size=10)
async def database_operation():
    # Isolated resource pool
    pass
```

**Configuration:**
- `BULKHEAD_MAX_WORKERS`: Max worker threads (default: 10)
- `BULKHEAD_MAX_SIZE`: Max concurrent tasks (default: 20)

---

### 5. Graceful Degradation
Allows services to continue operating with reduced functionality.

**Usage:**
```python
from shared_resilience.graceful_degradation import graceful_degradation

@graceful_degradation(
    fallback_func=fallback_handler,
    degraded_response={"status": "degraded", "data": []},
    service_name="workout-service"
)
async def get_workouts():
    # Primary implementation
    pass
```

---

### 6. HTTP Client Resilience
Resilient HTTP client for service-to-service communication.

**Usage:**
```python
from shared_resilience.http_client import resilient_get, resilient_post

# Simple GET request
response = await resilient_get("http://auth-service:8012/api/v1/users/123")

# POST with options
response = await resilient_post(
    "http://workout-service:8010/api/workouts",
    json=workout_data,
    timeout_level="critical",
    check_health=True,
    enable_deduplication=True,
    enable_tracing=True
)
```

**Features:**
- Circuit breaker protection
- Retry with exponential backoff
- Timeout hierarchies (critical, normal, background)
- Connection pooling
- Health check integration
- Request deduplication
- Distributed tracing

---

### 7. Health Check Dependencies
Check service health before making requests.

**Usage:**
```python
from shared_resilience.http_client import check_service_health

if await check_service_health("http://auth-service:8012"):
    # Service is healthy, make request
    response = await make_request()
else:
    # Service is down, use fallback
    return fallback_response()
```

---

### 8. Request Queuing
Queue requests when services are down.

**Usage:**
```python
from shared_resilience.request_queue import queued_request

# Automatically queues if service is down
result = await queued_request(
    service_url="http://workout-service:8010",
    method="POST",
    url="http://workout-service:8010/api/workouts",
    json=workout_data
)
```

---

### 9. Distributed Tracing
Track requests across services using correlation IDs.

**Usage:**
```python
from shared_resilience.tracing import trace_operation, extract_trace_headers

# Decorator approach
@trace_operation("get_user", "auth-service")
async def get_user(user_id: str):
    # Operation is automatically traced
    pass

# Context manager approach
from shared_resilience.tracing import TraceContext

with TraceContext("process_workout", "workout-service") as span:
    span.add_tag("user_id", user_id)
    # Process workout
    span.finish("success")

# Extract from incoming request
trace_info = extract_trace_headers(request.headers)
correlation_id = trace_info["correlation_id"]
```

---

### 10. Metrics Collection
Track resilience metrics for monitoring.

**Usage:**
```python
from shared_resilience.metrics import get_metrics_collector

metrics = get_metrics_collector()

# Record events
metrics.record_circuit_breaker_open("database")
metrics.record_retry(success=True)
metrics.record_timeout("http_request")
metrics.record_request(success=True, response_time=0.5)

# Get all metrics
all_metrics = metrics.get_metrics()
print(all_metrics)
```

**Metrics Tracked:**
- Circuit breaker states
- Retry counts and success rates
- Timeout occurrences
- Request success/failure rates
- Response times
- Health check results
- Queue statistics
- Error types

---

## Installation

The module is automatically available to all services. No additional installation needed.

## Integration

### In Service Code

1. **Add to path** (if not already done):
```python
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
shared_resilience_path = project_root / "shared-resilience"
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))
```

2. **Import and use**:
```python
from circuit_breaker import get_db_circuit_breaker
from http_client import resilient_get, check_service_health
from metrics import get_metrics_collector
from tracing import trace_operation
```

## Configuration

All resilience features are configurable via environment variables:

```bash
# Circuit Breaker
CIRCUIT_BREAKER_FAILURE_THRESHOLD=5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT=30

# HTTP Client
HTTP_TIMEOUT=10
HTTP_RETRY_ATTEMPTS=3
HTTP_MAX_CONNECTIONS=100
HTTP_MAX_KEEPALIVE=20
HTTP_TIMEOUT_CRITICAL=5
HTTP_TIMEOUT_NORMAL=10
HTTP_TIMEOUT_BACKGROUND=30

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60

# Bulkhead
BULKHEAD_MAX_WORKERS=10
BULKHEAD_MAX_SIZE=20
```

## Testing

See `QUICK_START_RESILIENCE.md` for testing guides.

## Documentation

- `README_RESILIENCE.md` - Complete resilience guide
- `FINAL_IMPLEMENTATION_REPORT.md` - Full implementation report
- `RESILIENCE_IMPLEMENTATION_SUMMARY.md` - Resilience patterns
