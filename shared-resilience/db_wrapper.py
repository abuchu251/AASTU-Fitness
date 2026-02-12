"""
Database session wrapper with circuit breaker protection.
"""
import sys
from pathlib import Path
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

# Add shared-resilience to path
shared_resilience_path = Path(__file__).parent
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from circuit_breaker import get_db_circuit_breaker, CircuitBreakerError
from loguru import logger


async def get_session_with_circuit_breaker(session_factory):
    """
    Wrap database session factory with circuit breaker protection.
    
    Args:
        session_factory: Async context manager that yields AsyncSession
        
    Yields:
        AsyncSession: Database session protected by circuit breaker
    """
    breaker = get_db_circuit_breaker()
    
    async def _create_session():
        """Internal function to create session, wrapped by circuit breaker."""
        async for session in session_factory():
            yield session
    
    try:
        # Check circuit state before creating session
        if hasattr(breaker, 'state'):
            from circuit_breaker import CircuitState
            if breaker.state == CircuitState.OPEN:
                if breaker.last_failure_time:
                    from datetime import datetime
                    time_since_failure = (datetime.now() - breaker.last_failure_time).total_seconds()
                    if time_since_failure < breaker.recovery_timeout:
                        raise CircuitBreakerError(
                            f"Database circuit breaker is OPEN. "
                            f"Retry after {breaker.recovery_timeout - int(time_since_failure)} seconds",
                            "database"
                        )
                    else:
                        breaker.state = CircuitState.HALF_OPEN
                        logger.info("Database circuit breaker transitioning to HALF_OPEN")
        
        # Create and yield session
        async for session in session_factory():
            try:
                yield session
                # Record success
                if hasattr(breaker, 'state'):
                    from circuit_breaker import CircuitState
                    if breaker.state == CircuitState.HALF_OPEN:
                        breaker.state = CircuitState.CLOSED
                        breaker.failure_count = 0
                        logger.info("Database circuit breaker recovered, transitioning to CLOSED")
                    elif breaker.state == CircuitState.CLOSED:
                        breaker.failure_count = 0
            except Exception as e:
                # Record failure
                if hasattr(breaker, 'failure_count'):
                    breaker.failure_count += 1
                    from datetime import datetime
                    breaker.last_failure_time = datetime.now()
                    
                    logger.warning(
                        f"Database circuit breaker failure {breaker.failure_count}/{breaker.failure_threshold}: {e}"
                    )
                    
                    # Check if we should open the circuit
                    if breaker.failure_count >= breaker.failure_threshold:
                        from circuit_breaker import CircuitState
                        if breaker.state == CircuitState.HALF_OPEN:
                            breaker.state = CircuitState.OPEN
                            logger.error("Database circuit breaker HALF_OPEN attempt failed, opening circuit")
                        elif breaker.state == CircuitState.CLOSED:
                            breaker.state = CircuitState.OPEN
                            logger.error(
                                f"Database circuit breaker opened after {breaker.failure_count} failures. "
                                f"Will retry after {breaker.recovery_timeout} seconds"
                            )
                raise
    except CircuitBreakerError:
        raise
    except Exception as e:
        # Wrap other exceptions that might indicate circuit should open
        if hasattr(breaker, 'failure_count'):
            breaker.failure_count += 1
            from datetime import datetime
            breaker.last_failure_time = datetime.now()
            
            if breaker.failure_count >= breaker.failure_threshold:
                from circuit_breaker import CircuitState
                if breaker.state == CircuitState.CLOSED:
                    breaker.state = CircuitState.OPEN
                    logger.error(
                        f"Database circuit breaker opened after {breaker.failure_count} failures. "
                        f"Will retry after {breaker.recovery_timeout} seconds"
                    )
        raise

