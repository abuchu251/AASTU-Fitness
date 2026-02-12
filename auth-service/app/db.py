"""Database configuration for auth service."""
import os
import sys
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# Add shared-resilience to path
project_root = Path(__file__).parent.parent.parent
shared_resilience_path = project_root / "shared-resilience"
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from circuit_breaker import get_db_circuit_breaker, CircuitBreakerError
from loguru import logger

DATABASE_URL = os.getenv(
    "AUTH_DB_URL",
    "postgresql+asyncpg://postgres:postgres@postgres-auth:5432/authdb"
)

# Kubernetes does not expand env var references inside env values (e.g. "$(POSTGRES_PASSWORD)").
# Normalize common placeholder patterns at runtime.
_db_password = os.getenv("POSTGRES_PASSWORD")
if _db_password:
    for _placeholder in ("$(POSTGRES_PASSWORD)", "${POSTGRES_PASSWORD}", "$POSTGRES_PASSWORD"):
        if _placeholder in DATABASE_URL:
            DATABASE_URL = DATABASE_URL.replace(_placeholder, _db_password)

# Timeout configuration
DB_QUERY_TIMEOUT = int(os.getenv("DB_QUERY_TIMEOUT", "10"))  # 10 seconds
DB_CONNECTION_TIMEOUT = int(os.getenv("DB_CONNECTION_TIMEOUT", "5"))  # 5 seconds

# Create async engine with timeout configuration
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    connect_args={
        "command_timeout": DB_QUERY_TIMEOUT,
        "server_settings": {
            "application_name": "auth-service"
        }
    },
    pool_pre_ping=True,  # Verify connections before using
    pool_recycle=3600,  # Recycle connections after 1 hour
)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()


async def get_session():
    """
    Get database session with circuit breaker protection.
    
    Yields:
        AsyncSession: Database session
        
    Raises:
        CircuitBreakerError: If database circuit breaker is open
    """
    breaker = get_db_circuit_breaker()
    
    async def _create_session():
        """Internal function to create session."""
        async with async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    # Check circuit state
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
    async for session in _create_session():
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


async def init_db():
    """Initialize database tables."""
    from app.models import User  # noqa
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

