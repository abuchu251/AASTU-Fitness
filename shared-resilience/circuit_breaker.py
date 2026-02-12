"""
Circuit Breaker implementation for resilience.

Circuit breakers prevent cascading failures by "opening" the circuit
when a service is experiencing failures, preventing further calls
until the service recovers.

States:
- CLOSED: Normal operation, requests pass through
- OPEN: Too many failures, requests fail fast
- HALF_OPEN: Testing if service recovered, allows limited requests
"""
import os
from enum import Enum
from typing import Callable, Any, Optional
from functools import wraps
from datetime import datetime, timedelta
from loguru import logger

# Import metrics (with lazy import to avoid circular dependency)
def _get_metrics():
    try:
        from .metrics import get_metrics_collector
        return get_metrics_collector()
    except ImportError:
        return None

try:
    from pybreaker import CircuitBreaker, CircuitBreakerError as PyBreakerError
    PYBREAKER_AVAILABLE = True
except ImportError:
    PYBREAKER_AVAILABLE = False
    logger.warning("pybreaker not installed. Circuit breaker will use fallback implementation.")


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Circuit is open, failing fast
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open."""
    def __init__(self, message: str, circuit_name: str):
        self.circuit_name = circuit_name
        super().__init__(message)


# Configuration from environment
CIRCUIT_BREAKER_FAILURE_THRESHOLD = int(os.getenv("CIRCUIT_BREAKER_FAILURE_THRESHOLD", "5"))
CIRCUIT_BREAKER_RECOVERY_TIMEOUT = int(os.getenv("CIRCUIT_BREAKER_RECOVERY_TIMEOUT", "30"))
CIRCUIT_BREAKER_EXPECTED_EXCEPTION = (Exception,)


class SimpleCircuitBreaker:
    """
    Simple circuit breaker implementation when pybreaker is not available.
    This is a basic implementation for development/testing.
    """
    def __init__(
        self,
        name: str,
        failure_threshold: int = CIRCUIT_BREAKER_FAILURE_THRESHOLD,
        recovery_timeout: int = CIRCUIT_BREAKER_RECOVERY_TIMEOUT,
        expected_exception: tuple = CIRCUIT_BREAKER_EXPECTED_EXCEPTION
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitState.CLOSED
        self.half_open_attempts = 0
        self.max_half_open_attempts = 3
    
    async def call_async(self, func: Callable, *args, **kwargs) -> Any:
        """Execute async function with circuit breaker protection."""
        # Check if circuit should transition from OPEN to HALF_OPEN
        if self.state == CircuitState.OPEN:
            if self.last_failure_time:
                time_since_failure = (datetime.now() - self.last_failure_time).total_seconds()
                if time_since_failure >= self.recovery_timeout:
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_attempts = 0
                    logger.info(f"Circuit breaker '{self.name}' transitioning to HALF_OPEN")
                else:
                    raise CircuitBreakerError(
                        f"Circuit breaker '{self.name}' is OPEN. "
                        f"Retry after {self.recovery_timeout - int(time_since_failure)} seconds",
                        self.name
                    )
        
        # Execute function
        try:
            result = await func(*args, **kwargs)
            # Success - reset failure count and close circuit if half-open
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.half_open_attempts = 0
                logger.info(f"Circuit breaker '{self.name}' recovered, transitioning to CLOSED")
            elif self.state == CircuitState.CLOSED:
                self.failure_count = 0  # Reset on success
            
            return result
            
        except self.expected_exception as e:
            # Failure - increment count
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            
            logger.warning(
                f"Circuit breaker '{self.name}' failure {self.failure_count}/{self.failure_threshold}: {e}"
            )
            
            # Check if we should open the circuit
            if self.failure_count >= self.failure_threshold:
                if self.state == CircuitState.HALF_OPEN:
                    # Half-open attempt failed, go back to open
                    self.state = CircuitState.OPEN
                    self.half_open_attempts = 0
                    logger.error(f"Circuit breaker '{self.name}' HALF_OPEN attempt failed, opening circuit")
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
                elif self.state == CircuitState.CLOSED:
                    # Too many failures, open the circuit
                    self.state = CircuitState.OPEN
                    logger.error(
                        f"Circuit breaker '{self.name}' opened after {self.failure_count} failures. "
                        f"Will retry after {self.recovery_timeout} seconds"
                    )
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
            
            # If half-open and we've tried enough, go back to open
            if self.state == CircuitState.HALF_OPEN:
                self.half_open_attempts += 1
                if self.half_open_attempts >= self.max_half_open_attempts:
                    self.state = CircuitState.OPEN
                    self.half_open_attempts = 0
                    logger.error(f"Circuit breaker '{self.name}' HALF_OPEN attempts exhausted, opening circuit")
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
            
            raise
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute sync function with circuit breaker protection."""
        # Check if circuit should transition from OPEN to HALF_OPEN
        if self.state == CircuitState.OPEN:
            if self.last_failure_time:
                time_since_failure = (datetime.now() - self.last_failure_time).total_seconds()
                if time_since_failure >= self.recovery_timeout:
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_attempts = 0
                    logger.info(f"Circuit breaker '{self.name}' transitioning to HALF_OPEN")
                else:
                    raise CircuitBreakerError(
                        f"Circuit breaker '{self.name}' is OPEN. "
                        f"Retry after {self.recovery_timeout - int(time_since_failure)} seconds",
                        self.name
                    )
        
        # Execute function
        try:
            result = func(*args, **kwargs)
            # Success - reset failure count and close circuit if half-open
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.half_open_attempts = 0
                logger.info(f"Circuit breaker '{self.name}' recovered, transitioning to CLOSED")
            elif self.state == CircuitState.CLOSED:
                self.failure_count = 0  # Reset on success
            
            return result
            
        except self.expected_exception as e:
            # Failure - increment count
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            
            logger.warning(
                f"Circuit breaker '{self.name}' failure {self.failure_count}/{self.failure_threshold}: {e}"
            )
            
            # Check if we should open the circuit
            if self.failure_count >= self.failure_threshold:
                if self.state == CircuitState.HALF_OPEN:
                    # Half-open attempt failed, go back to open
                    self.state = CircuitState.OPEN
                    self.half_open_attempts = 0
                    logger.error(f"Circuit breaker '{self.name}' HALF_OPEN attempt failed, opening circuit")
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
                elif self.state == CircuitState.CLOSED:
                    # Too many failures, open the circuit
                    self.state = CircuitState.OPEN
                    logger.error(
                        f"Circuit breaker '{self.name}' opened after {self.failure_count} failures. "
                        f"Will retry after {self.recovery_timeout} seconds"
                    )
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
            
            # If half-open and we've tried enough, go back to open
            if self.state == CircuitState.HALF_OPEN:
                self.half_open_attempts += 1
                if self.half_open_attempts >= self.max_half_open_attempts:
                    self.state = CircuitState.OPEN
                    self.half_open_attempts = 0
                    logger.error(f"Circuit breaker '{self.name}' HALF_OPEN attempts exhausted, opening circuit")
                    # Record metrics
                    metrics = _get_metrics()
                    if metrics:
                        metrics.record_circuit_breaker_open(self.name)
            
            raise
    
    @property
    def current_state(self) -> str:
        """Get current circuit state as string."""
        return self.state.value


# Global circuit breaker instances
_db_circuit_breaker: Optional[Any] = None
_rabbitmq_circuit_breaker: Optional[Any] = None
_http_circuit_breaker: Optional[Any] = None


def get_db_circuit_breaker():
    """Get or create database circuit breaker."""
    global _db_circuit_breaker
    
    if _db_circuit_breaker is None:
        if PYBREAKER_AVAILABLE:
            _db_circuit_breaker = CircuitBreaker(
                fail_max=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                reset_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT,
                name="database"
            )
            logger.info("Database circuit breaker initialized (pybreaker)")
        else:
            _db_circuit_breaker = SimpleCircuitBreaker(
                name="database",
                failure_threshold=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                recovery_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT
            )
            logger.info("Database circuit breaker initialized (simple)")
    
    return _db_circuit_breaker


def get_rabbitmq_circuit_breaker():
    """Get or create RabbitMQ circuit breaker."""
    global _rabbitmq_circuit_breaker
    
    if _rabbitmq_circuit_breaker is None:
        if PYBREAKER_AVAILABLE:
            _rabbitmq_circuit_breaker = CircuitBreaker(
                fail_max=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                reset_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT,
                name="rabbitmq"
            )
            logger.info("RabbitMQ circuit breaker initialized (pybreaker)")
        else:
            _rabbitmq_circuit_breaker = SimpleCircuitBreaker(
                name="rabbitmq",
                failure_threshold=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                recovery_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT
            )
            logger.info("RabbitMQ circuit breaker initialized (simple)")
    
    return _rabbitmq_circuit_breaker


def get_http_circuit_breaker():
    """Get or create HTTP client circuit breaker."""
    global _http_circuit_breaker
    
    if _http_circuit_breaker is None:
        if PYBREAKER_AVAILABLE:
            _http_circuit_breaker = CircuitBreaker(
                fail_max=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                reset_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT,
                name="http"
            )
            logger.info("HTTP circuit breaker initialized (pybreaker)")
        else:
            _http_circuit_breaker = SimpleCircuitBreaker(
                name="http",
                failure_threshold=CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                recovery_timeout=CIRCUIT_BREAKER_RECOVERY_TIMEOUT
            )
            logger.info("HTTP circuit breaker initialized (simple)")
    
    return _http_circuit_breaker


def circuit_breaker_decorator(circuit_breaker_func: Callable):
    """
    Decorator to apply circuit breaker to a function.
    
    Usage:
        @circuit_breaker_decorator(get_db_circuit_breaker)
        async def my_db_function():
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            breaker = circuit_breaker_func()
            try:
                # pybreaker doesn't natively support async, so we use SimpleCircuitBreaker for async
                # or wrap the async call for pybreaker
                if PYBREAKER_AVAILABLE and isinstance(breaker, CircuitBreaker):
                    # For pybreaker with async, we need to check circuit state manually
                    if breaker.current_state == 'open':
                        raise CircuitBreakerError(
                            f"Circuit breaker '{breaker.name}' is OPEN",
                            breaker.name
                        )
                    try:
                        # Execute async function and let pybreaker track the result
                        result = await func(*args, **kwargs)
                        breaker.call(lambda: None)  # Record success
                        return result
                    except Exception as e:
                        breaker.call(lambda: (_ for _ in ()).throw(type(e)(str(e))))  # Record failure
                        raise
                else:
                    # SimpleCircuitBreaker with async support
                    return await breaker.call_async(func, *args, **kwargs)
            except (PyBreakerError, CircuitBreakerError) as e:
                logger.error(f"Circuit breaker opened: {e}")
                raise CircuitBreakerError(str(e), breaker.name if hasattr(breaker, 'name') else 'unknown')
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            breaker = circuit_breaker_func()
            try:
                if PYBREAKER_AVAILABLE and isinstance(breaker, CircuitBreaker):
                    return breaker.call(func, *args, **kwargs)
                else:
                    return breaker.call(func, *args, **kwargs)
            except (PyBreakerError, CircuitBreakerError) as e:
                logger.error(f"Circuit breaker opened: {e}")
                raise CircuitBreakerError(str(e), breaker.name if hasattr(breaker, 'name') else 'unknown')
        
        # Return appropriate wrapper based on function type
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

