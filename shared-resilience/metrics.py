"""
Metrics collection for resilience patterns.

Tracks circuit breaker states, retry counts, timeouts, and other resilience metrics.
"""
import time
from typing import Dict, List, Optional
from collections import defaultdict, deque
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from loguru import logger


@dataclass
class ResilienceMetrics:
    """Metrics for resilience patterns."""
    # Circuit breaker metrics
    circuit_breaker_open_count: int = 0
    circuit_breaker_recovery_count: int = 0
    circuit_breaker_failure_count: int = 0
    
    # Retry metrics
    retry_count: int = 0
    retry_success_count: int = 0
    retry_failure_count: int = 0
    
    # Timeout metrics
    timeout_count: int = 0
    timeout_by_operation: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    
    # Request metrics
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    # Health check metrics
    health_check_count: int = 0
    health_check_failures: int = 0
    
    # Queue metrics
    queued_requests: int = 0
    processed_queued_requests: int = 0
    dropped_queued_requests: int = 0
    
    # Response time metrics
    response_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    average_response_time: float = 0.0
    
    # Error metrics
    error_by_type: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    
    # Timestamps
    last_updated: Optional[datetime] = None


class MetricsCollector:
    """
    Collects and aggregates resilience metrics.
    """
    def __init__(self):
        self.metrics = ResilienceMetrics()
        self._lock = False  # Simple lock (can be enhanced with threading.Lock)
    
    def record_circuit_breaker_open(self, circuit_name: str):
        """Record circuit breaker opening."""
        self.metrics.circuit_breaker_open_count += 1
        self.metrics.last_updated = datetime.now()
        logger.debug(f"Circuit breaker '{circuit_name}' opened (total: {self.metrics.circuit_breaker_open_count})")
    
    def record_circuit_breaker_recovery(self, circuit_name: str):
        """Record circuit breaker recovery."""
        self.metrics.circuit_breaker_recovery_count += 1
        self.metrics.last_updated = datetime.now()
        logger.debug(f"Circuit breaker '{circuit_name}' recovered (total: {self.metrics.circuit_breaker_recovery_count})")
    
    def record_circuit_breaker_failure(self, circuit_name: str):
        """Record circuit breaker failure."""
        self.metrics.circuit_breaker_failure_count += 1
        self.metrics.last_updated = datetime.now()
    
    def record_retry(self, success: bool = False):
        """Record retry attempt."""
        self.metrics.retry_count += 1
        if success:
            self.metrics.retry_success_count += 1
        else:
            self.metrics.retry_failure_count += 1
        self.metrics.last_updated = datetime.now()
    
    def record_timeout(self, operation: str = "unknown"):
        """Record timeout occurrence."""
        self.metrics.timeout_count += 1
        self.metrics.timeout_by_operation[operation] += 1
        self.metrics.last_updated = datetime.now()
        logger.warning(f"Timeout recorded for operation: {operation}")
    
    def record_request(self, success: bool, response_time: Optional[float] = None, error_type: Optional[str] = None):
        """Record request attempt."""
        self.metrics.total_requests += 1
        
        if success:
            self.metrics.successful_requests += 1
        else:
            self.metrics.failed_requests += 1
            if error_type:
                self.metrics.error_by_type[error_type] += 1
        
        if response_time:
            self.metrics.response_times.append(response_time)
            # Update average
            if self.metrics.response_times:
                self.metrics.average_response_time = sum(self.metrics.response_times) / len(self.metrics.response_times)
        
        self.metrics.last_updated = datetime.now()
    
    def record_health_check(self, healthy: bool):
        """Record health check result."""
        self.metrics.health_check_count += 1
        if not healthy:
            self.metrics.health_check_failures += 1
        self.metrics.last_updated = datetime.now()
    
    def record_queue_enqueue(self):
        """Record request queued."""
        self.metrics.queued_requests += 1
        self.metrics.last_updated = datetime.now()
    
    def record_queue_process(self, success: bool):
        """Record queued request processed."""
        if success:
            self.metrics.processed_queued_requests += 1
        else:
            self.metrics.dropped_queued_requests += 1
        self.metrics.last_updated = datetime.now()
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all metrics as dictionary."""
        return {
            "circuit_breaker": {
                "open_count": self.metrics.circuit_breaker_open_count,
                "recovery_count": self.metrics.circuit_breaker_recovery_count,
                "failure_count": self.metrics.circuit_breaker_failure_count
            },
            "retries": {
                "total": self.metrics.retry_count,
                "successful": self.metrics.retry_success_count,
                "failed": self.metrics.retry_failure_count,
                "success_rate": (
                    self.metrics.retry_success_count / self.metrics.retry_count
                    if self.metrics.retry_count > 0 else 0
                )
            },
            "timeouts": {
                "total": self.metrics.timeout_count,
                "by_operation": dict(self.metrics.timeout_by_operation)
            },
            "requests": {
                "total": self.metrics.total_requests,
                "successful": self.metrics.successful_requests,
                "failed": self.metrics.failed_requests,
                "success_rate": (
                    self.metrics.successful_requests / self.metrics.total_requests
                    if self.metrics.total_requests > 0 else 0
                ),
                "average_response_time": self.metrics.average_response_time
            },
            "health_checks": {
                "total": self.metrics.health_check_count,
                "failures": self.metrics.health_check_failures,
                "failure_rate": (
                    self.metrics.health_check_failures / self.metrics.health_check_count
                    if self.metrics.health_check_count > 0 else 0
                )
            },
            "queue": {
                "queued": self.metrics.queued_requests,
                "processed": self.metrics.processed_queued_requests,
                "dropped": self.metrics.dropped_queued_requests
            },
            "errors": {
                "by_type": dict(self.metrics.error_by_type)
            },
            "last_updated": self.metrics.last_updated.isoformat() if self.metrics.last_updated else None
        }
    
    def reset_metrics(self):
        """Reset all metrics."""
        self.metrics = ResilienceMetrics()
        logger.info("Metrics reset")


# Global metrics collector
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create global metrics collector."""
    global _metrics_collector
    
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
        logger.info("Metrics collector initialized")
    
    return _metrics_collector

