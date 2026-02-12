"""
RabbitMQ helper functions with circuit breaker protection.
"""
import sys
import os
from pathlib import Path

# Add shared-resilience to path
shared_resilience_path = Path(__file__).parent
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from .circuit_breaker import get_rabbitmq_circuit_breaker, CircuitBreakerError
from loguru import logger


async def execute_rabbitmq_with_circuit_breaker(func, *args, **kwargs):
    """
    Execute a RabbitMQ operation with circuit breaker protection.
    
    Args:
        func: Async function to execute
        *args: Function arguments
        **kwargs: Function keyword arguments
        
    Returns:
        Function result
        
    Raises:
        CircuitBreakerError: If circuit is open
    """
    breaker = get_rabbitmq_circuit_breaker()
    
    try:
        # Check if circuit is open (for SimpleCircuitBreaker)
        if hasattr(breaker, 'state'):
            from .circuit_breaker import CircuitState
            if breaker.state == CircuitState.OPEN:
                if breaker.last_failure_time:
                    from datetime import datetime
                    time_since_failure = (datetime.now() - breaker.last_failure_time).total_seconds()
                    if time_since_failure < breaker.recovery_timeout:
                        raise CircuitBreakerError(
                            f"RabbitMQ circuit breaker is OPEN. "
                            f"Retry after {breaker.recovery_timeout - int(time_since_failure)} seconds",
                            "rabbitmq"
                        )
                    else:
                        # Transition to half-open
                        breaker.state = CircuitState.HALF_OPEN
                        logger.info("RabbitMQ circuit breaker transitioning to HALF_OPEN")
        
        # Execute function
        result = await func(*args, **kwargs)
        
        # Record success
        if hasattr(breaker, 'state'):
            from .circuit_breaker import CircuitState
            if breaker.state == CircuitState.HALF_OPEN:
                breaker.state = CircuitState.CLOSED
                breaker.failure_count = 0
                logger.info("RabbitMQ circuit breaker recovered, transitioning to CLOSED")
            elif breaker.state == CircuitState.CLOSED:
                breaker.failure_count = 0
        
        return result
        
    except Exception as e:
        # Record failure
        if hasattr(breaker, 'failure_count'):
            breaker.failure_count += 1
            from datetime import datetime
            breaker.last_failure_time = datetime.now()
            
            logger.warning(
                f"RabbitMQ circuit breaker failure {breaker.failure_count}/{breaker.failure_threshold}: {e}"
            )
            
            # Check if we should open the circuit
            if breaker.failure_count >= breaker.failure_threshold:
                from .circuit_breaker import CircuitState
                if breaker.state == CircuitState.HALF_OPEN:
                    breaker.state = CircuitState.OPEN
                    logger.error("RabbitMQ circuit breaker HALF_OPEN attempt failed, opening circuit")
                elif breaker.state == CircuitState.CLOSED:
                    breaker.state = CircuitState.OPEN
                    logger.error(
                        f"RabbitMQ circuit breaker opened after {breaker.failure_count} failures. "
                        f"Will retry after {breaker.recovery_timeout} seconds"
                    )
        
        raise

