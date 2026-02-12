"""
Example usage of all resilience patterns.

This file demonstrates how to use all resilience patterns in your services.
"""
import asyncio
from shared_resilience.http_client import (
    resilient_get,
    resilient_post,
    check_service_health,
    queued_request
)
from shared_resilience.circuit_breaker import get_db_circuit_breaker
from shared_resilience.bulkhead import bulkhead
from shared_resilience.graceful_degradation import graceful_degradation
from shared_resilience.tracing import trace_operation, TraceContext
from shared_resilience.metrics import get_metrics_collector


# Example 1: Resilient HTTP Request
async def example_http_request():
    """Example of making resilient HTTP request."""
    try:
        response = await resilient_get(
            "http://auth-service:8012/api/v1/users/123",
            timeout_level="normal",
            check_health=True,
            enable_deduplication=True,
            enable_tracing=True
        )
        return response.json()
    except Exception as e:
        print(f"Request failed: {e}")
        return None


# Example 2: Request with Queuing
async def example_queued_request():
    """Example of queued request when service is down."""
    result = await queued_request(
        service_url="http://workout-service:8010",
        method="POST",
        url="http://workout-service:8010/api/workouts",
        json={"activity_type": "running", "duration_minutes": 30}
    )
    return result


# Example 3: Circuit Breaker
async def example_circuit_breaker():
    """Example of using circuit breaker."""
    breaker = get_db_circuit_breaker()
    
    try:
        result = await breaker.call_async(
            lambda: asyncio.sleep(0.1)  # Simulate DB operation
        )
        return result
    except Exception as e:
        print(f"Circuit breaker error: {e}")
        return None


# Example 4: Bulkhead Pattern
@bulkhead('database', max_workers=5, max_size=10)
async def example_bulkhead_operation():
    """Example of bulkhead pattern."""
    # This operation runs in isolated resource pool
    await asyncio.sleep(0.1)
    return "success"


# Example 5: Graceful Degradation
async def fallback_handler():
    """Fallback function for graceful degradation."""
    return {"status": "degraded", "data": []}


@graceful_degradation(
    fallback_func=fallback_handler,
    degraded_response={"status": "degraded", "data": []},
    service_name="example-service"
)
async def example_graceful_degradation():
    """Example of graceful degradation."""
    # Primary implementation
    # If this fails, fallback_handler is called
    return {"status": "full", "data": [1, 2, 3]}


# Example 6: Distributed Tracing
@trace_operation("get_user_data", "example-service")
async def example_tracing():
    """Example of distributed tracing."""
    with TraceContext("database_query", "example-service") as span:
        span.add_tag("query_type", "select")
        span.add_tag("table", "users")
        
        # Simulate operation
        await asyncio.sleep(0.1)
        
        span.finish("success")
        return {"user_id": "123"}


# Example 7: Health Check
async def example_health_check():
    """Example of health check."""
    if await check_service_health("http://auth-service:8012"):
        print("Service is healthy")
        # Make request
    else:
        print("Service is down, using fallback")
        # Use fallback


# Example 8: Metrics
async def example_metrics():
    """Example of metrics collection."""
    metrics = get_metrics_collector()
    
    # Record events
    metrics.record_circuit_breaker_open("database")
    metrics.record_retry(success=True)
    metrics.record_request(success=True, response_time=0.5)
    
    # Get all metrics
    all_metrics = metrics.get_metrics()
    print(f"Success rate: {all_metrics['requests']['success_rate']}")
    print(f"Average response time: {all_metrics['requests']['average_response_time']}")


# Example 9: Combined Usage
async def example_combined():
    """Example combining multiple patterns."""
    # Check health first
    if not await check_service_health("http://service:port"):
        # Service is down, use graceful degradation
        return await fallback_handler()
    
    # Service is up, make resilient request
    try:
        response = await resilient_post(
            "http://service:port/api/endpoint",
            json={"data": "example"},
            timeout_level="critical",
            check_health=False,  # Already checked
            enable_tracing=True
        )
        return response.json()
    except Exception as e:
        # Request failed, use fallback
        return await fallback_handler()


if __name__ == "__main__":
    # Run examples
    asyncio.run(example_http_request())
    asyncio.run(example_metrics())

