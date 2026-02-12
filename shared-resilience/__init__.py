"""
Shared resilience utilities for all microservices.
Includes circuit breaker, timeout, retry patterns, rate limiting, bulkhead, and graceful degradation.
"""

from .circuit_breaker import (
    get_db_circuit_breaker,
    get_rabbitmq_circuit_breaker,
    get_http_circuit_breaker,
    CircuitBreakerError
)
from .rate_limiter import (
    RateLimiter,
    get_rate_limiter,
    rate_limit_middleware
)
from .bulkhead import (
    BulkheadPool,
    get_bulkhead_pool,
    bulkhead
)
from .graceful_degradation import (
    GracefulDegradation,
    DegradationMode,
    graceful_degradation,
    fallback_empty_list,
    fallback_empty_dict
)
from .http_client import (
    get_http_client,
    check_service_health,
    resilient_http_request,
    resilient_get,
    resilient_post,
    resilient_put,
    resilient_delete,
    shutdown_http_client
)
from .request_queue import (
    RequestQueue,
    get_request_queue,
    queued_request
)
from .metrics import (
    MetricsCollector,
    ResilienceMetrics,
    get_metrics_collector
)
from .tracing import (
    get_correlation_id,
    set_correlation_id,
    get_request_id,
    set_request_id,
    generate_trace_id,
    TraceSpan,
    TraceContext,
    trace_operation,
    extract_trace_headers,
    inject_trace_headers
)

__all__ = [
    'get_db_circuit_breaker',
    'get_rabbitmq_circuit_breaker',
    'get_http_circuit_breaker',
    'CircuitBreakerError',
    'RateLimiter',
    'get_rate_limiter',
    'rate_limit_middleware',
    'BulkheadPool',
    'get_bulkhead_pool',
    'bulkhead',
    'GracefulDegradation',
    'DegradationMode',
    'graceful_degradation',
    'fallback_empty_list',
    'fallback_empty_dict',
    'get_http_client',
    'check_service_health',
    'resilient_http_request',
    'resilient_get',
    'resilient_post',
    'resilient_put',
    'resilient_delete',
    'shutdown_http_client',
    'RequestQueue',
    'get_request_queue',
    'queued_request',
    'MetricsCollector',
    'ResilienceMetrics',
    'get_metrics_collector',
    'get_correlation_id',
    'set_correlation_id',
    'get_request_id',
    'set_request_id',
    'generate_trace_id',
    'TraceSpan',
    'TraceContext',
    'trace_operation',
    'extract_trace_headers',
    'inject_trace_headers'
]

