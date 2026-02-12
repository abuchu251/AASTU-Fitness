# How to Use Resilience Patterns

## Quick Reference Guide

This guide shows you how to use all resilience patterns in your services.

---

## 1. HTTP Client Resilience

### Basic Usage

```python
from shared_resilience.http_client import resilient_get, resilient_post

# Simple GET request
response = await resilient_get("http://auth-service:8012/api/v1/users/123")
data = response.json()

# POST request with options
response = await resilient_post(
    "http://workout-service:8010/api/workouts",
    json={"activity_type": "running", "duration_minutes": 30},
    timeout_level="critical",  # Use critical timeout (5s)
    check_health=True,          # Check health before request
    enable_deduplication=True,   # Deduplicate identical requests
    enable_tracing=True         # Add correlation ID
)
```

### Advanced Usage

```python
from shared_resilience.http_client import resilient_http_request

response = await resilient_http_request(
    method="PUT",
    url="http://service:port/api/endpoint",
    timeout=15,                 # Custom timeout
    timeout_level="normal",     # Or use hierarchy
    check_health=True,
    enable_deduplication=True,
    enable_tracing=True,
    headers={"Custom-Header": "value"},
    json={"data": "example"}
)
```

---

## 2. Request Queuing

### Automatic Queuing

```python
from shared_resilience.request_queue import queued_request

# Automatically queues if service is down
result = await queued_request(
    service_url="http://workout-service:8010",
    method="POST",
    url="http://workout-service:8010/api/workouts",
    json=workout_data
)

# Check result status
if isinstance(result, dict) and result.get("status") == "queued":
    print(f"Request queued: {result['request_id']}")
else:
    # Request was processed immediately
    print(f"Response: {result.json()}")
```

### Manual Queue Management

```python
from shared_resilience.request_queue import get_request_queue

queue = get_request_queue("http://service:port", max_size=1000)

# Enqueue request
result = await queue.enqueue("POST", "http://service:port/api/endpoint", json=data)

# Check queue size
size = queue.get_queue_size()

# Clear queue if needed
queue.clear_queue()
```

---

## 3. Health Check Dependencies

### Check Before Request

```python
from shared_resilience.http_client import check_service_health

service_url = "http://auth-service:8012"

if await check_service_health(service_url):
    # Service is healthy, make request
    response = await make_request()
else:
    # Service is down, use fallback
    return {"status": "degraded", "data": []}
```

### Periodic Health Checks

```python
import asyncio

async def monitor_service_health():
    while True:
        is_healthy = await check_service_health("http://service:port")
        if not is_healthy:
            logger.warning("Service is unhealthy")
        await asyncio.sleep(30)  # Check every 30 seconds
```

---

## 4. Distributed Tracing

### Decorator Approach

```python
from shared_resilience.tracing import trace_operation

@trace_operation("get_user", "auth-service")
async def get_user(user_id: str):
    # Operation is automatically traced
    # Correlation ID is set in context
    return await database.get_user(user_id)
```

### Context Manager Approach

```python
from shared_resilience.tracing import TraceContext

async def process_workout(workout_data):
    with TraceContext("process_workout", "workout-service") as span:
        span.add_tag("user_id", workout_data["user_id"])
        span.add_tag("activity_type", workout_data["activity_type"])
        
        # Process workout
        result = await process(workout_data)
        
        span.finish("success")
        return result
```

### Extract from Incoming Request

```python
from fastapi import Request
from shared_resilience.tracing import extract_trace_headers

@app.post("/api/endpoint")
async def endpoint(request: Request):
    # Extract correlation ID from headers
    trace_info = extract_trace_headers(dict(request.headers))
    correlation_id = trace_info["correlation_id"]
    
    # Use correlation ID in logs
    logger.info(f"Processing request with correlation ID: {correlation_id}")
```

### Inject into Outgoing Request

```python
from shared_resilience.tracing import inject_trace_headers

# Headers are automatically injected in resilient_http_request
# Or manually:
headers = inject_trace_headers()
response = await http_client.post(url, json=data, headers=headers)
```

---

## 5. Metrics Collection

### Record Events

```python
from shared_resilience.metrics import get_metrics_collector

metrics = get_metrics_collector()

# Record circuit breaker events
metrics.record_circuit_breaker_open("database")
metrics.record_circuit_breaker_recovery("database")

# Record retries
metrics.record_retry(success=True)
metrics.record_retry(success=False)

# Record timeouts
metrics.record_timeout("http_request")
metrics.record_timeout("database_query", operation="select")

# Record requests
metrics.record_request(success=True, response_time=0.5)
metrics.record_request(success=False, error_type="TimeoutError")

# Record health checks
metrics.record_health_check(healthy=True)
metrics.record_health_check(healthy=False)

# Record queue events
metrics.record_queue_enqueue()
metrics.record_queue_process(success=True)
```

### Get Metrics

```python
from shared_resilience.metrics import get_metrics_collector

metrics = get_metrics_collector()
all_metrics = metrics.get_metrics()

# Access specific metrics
circuit_breaker_opens = all_metrics["circuit_breaker"]["open_count"]
success_rate = all_metrics["requests"]["success_rate"]
avg_response_time = all_metrics["requests"]["average_response_time"]
retry_success_rate = all_metrics["retries"]["success_rate"]
```

### Expose Metrics Endpoint

```python
from fastapi import FastAPI
from shared_resilience.metrics_endpoint import router

app = FastAPI()
app.include_router(router)

# Access at: GET /metrics/resilience
# Reset at: POST /metrics/resilience/reset
```

---

## 6. Bulkhead Pattern

### Decorator Approach

```python
from shared_resilience.bulkhead import bulkhead

@bulkhead('database', max_workers=5, max_size=10)
async def database_operation():
    # Runs in isolated resource pool
    return await db.query()

@bulkhead('rabbitmq', max_workers=3, max_size=5)
async def rabbitmq_operation():
    # Different isolated pool
    return await publish_message()
```

### Manual Pool Management

```python
from shared_resilience.bulkhead import get_bulkhead_pool

pool = get_bulkhead_pool('database', max_workers=5, max_size=10)

# Execute in pool
result = await pool.execute_async(database_operation)

# Get statistics
stats = pool.get_stats()
print(f"Active tasks: {stats['active_tasks']}/{stats['max_size']}")
```

---

## 7. Graceful Degradation

### Decorator Approach

```python
from shared_resilience.graceful_degradation import graceful_degradation

async def fallback_get_workouts():
    # Return cached or default data
    return {"status": "degraded", "workouts": []}

@graceful_degradation(
    fallback_func=fallback_get_workouts,
    degraded_response={"status": "degraded", "data": []},
    service_name="workout-service"
)
async def get_workouts():
    # Primary implementation
    return await database.get_workouts()
```

### Manual Degradation

```python
from shared_resilience.graceful_degradation import GracefulDegradation

degradation = GracefulDegradation("workout-service")

# Check if degraded
if degradation.is_degraded():
    return fallback_response()

# Set degradation mode
degradation.set_mode("degraded")
```

---

## 8. Combined Patterns

### Complete Example

```python
from shared_resilience.http_client import resilient_post, check_service_health
from shared_resilience.request_queue import queued_request
from shared_resilience.tracing import trace_operation
from shared_resilience.graceful_degradation import graceful_degradation

async def fallback_handler():
    return {"status": "degraded", "data": []}

@graceful_degradation(
    fallback_func=fallback_handler,
    degraded_response={"status": "degraded"},
    service_name="workout-service"
)
@trace_operation("submit_workout", "workout-service")
async def submit_workout(workout_data):
    # Check health first
    if not await check_service_health("http://workout-service:8010"):
        # Service is down, queue request
        return await queued_request(
            service_url="http://workout-service:8010",
            method="POST",
            url="http://workout-service:8010/api/workouts",
            json=workout_data
        )
    
    # Service is healthy, make resilient request
    response = await resilient_post(
        "http://workout-service:8010/api/workouts",
        json=workout_data,
        timeout_level="critical",
        check_health=False,  # Already checked
        enable_tracing=True
    )
    
    return response.json()
```

---

## 9. Integration with FastAPI

### Add Metrics Endpoint

```python
from fastapi import FastAPI
from shared_resilience.metrics_endpoint import router

app = FastAPI()
app.include_router(router, prefix="/api/v1")
```

### Add Tracing Middleware

```python
from fastapi import Request
from shared_resilience.tracing import extract_trace_headers

@app.middleware("http")
async def tracing_middleware(request: Request, call_next):
    # Extract trace headers
    extract_trace_headers(dict(request.headers))
    
    response = await call_next(request)
    return response
```

### Use in Endpoints

```python
from shared_resilience.http_client import resilient_get
from shared_resilience.tracing import trace_operation

@trace_operation("get_leaderboard", "leaderboard-service")
@app.get("/api/leaderboard")
async def get_leaderboard():
    # Make resilient call to another service
    response = await resilient_get(
        "http://analytics-service:8020/api/v1/leaderboard/top?n=10",
        timeout_level="normal"
    )
    return response.json()
```

---

## Configuration

All patterns are configurable via environment variables:

```bash
# HTTP Client
HTTP_TIMEOUT=10
HTTP_RETRY_ATTEMPTS=3
HTTP_MAX_CONNECTIONS=100
HTTP_TIMEOUT_CRITICAL=5
HTTP_TIMEOUT_NORMAL=10
HTTP_TIMEOUT_BACKGROUND=30

# Circuit Breaker
CIRCUIT_BREAKER_FAILURE_THRESHOLD=5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT=30

# Bulkhead
BULKHEAD_MAX_WORKERS=10
BULKHEAD_MAX_SIZE=20
```

---

## Best Practices

1. **Always check health** before making requests to critical services
2. **Use timeout hierarchies** based on operation criticality
3. **Enable tracing** for production debugging
4. **Monitor metrics** regularly
5. **Use graceful degradation** for non-critical features
6. **Queue requests** when services are down
7. **Use bulkhead** to isolate resource pools
8. **Enable deduplication** for idempotent operations

---

## Examples

See `shared-resilience/example_usage.py` for complete examples.

