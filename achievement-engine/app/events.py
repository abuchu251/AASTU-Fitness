import os
import json
import uuid
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from aio_pika import connect_robust, Message, DeliveryMode, ExchangeType
from aio_pika.abc import AbstractConnection, AbstractChannel, AbstractExchange
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger
from dotenv import load_dotenv

# Add shared-resilience to path
project_root = Path(__file__).parent.parent.parent
shared_resilience_path = project_root / "shared-resilience"
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from circuit_breaker import get_rabbitmq_circuit_breaker, CircuitBreakerError

load_dotenv()

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://admin:admin@localhost:5672/")

_rmq_user = os.getenv("RABBITMQ_USERNAME")
_rmq_pass = os.getenv("RABBITMQ_PASSWORD")
if _rmq_user:
    for _placeholder in ("$(RABBITMQ_USERNAME)", "${RABBITMQ_USERNAME}", "$RABBITMQ_USERNAME"):
        if _placeholder in RABBITMQ_URL:
            RABBITMQ_URL = RABBITMQ_URL.replace(_placeholder, _rmq_user)
if _rmq_pass:
    for _placeholder in ("$(RABBITMQ_PASSWORD)", "${RABBITMQ_PASSWORD}", "$RABBITMQ_PASSWORD"):
        if _placeholder in RABBITMQ_URL:
            RABBITMQ_URL = RABBITMQ_URL.replace(_placeholder, _rmq_pass)
EXCHANGE_NAME = "fitness-events"
ROUTING_KEY = "achievement.unlocked"

# Global connection and channel for reuse
_connection: Optional[AbstractConnection] = None
_channel: Optional[AbstractChannel] = None
_exchange: Optional[AbstractExchange] = None


async def _get_rabbitmq_connection_internal() -> Tuple[AbstractConnection, AbstractChannel, AbstractExchange]:
    """
    Internal function to get or create RabbitMQ connection.
    This is wrapped by circuit breaker in get_rabbitmq_connection().
    """
    global _connection, _channel, _exchange
    
    # Check if connection exists and is open
    if _connection and not _connection.is_closed:
        if _channel and not _channel.is_closed:
            if _exchange:
                return _connection, _channel, _exchange
    
    # Close existing connections if they exist
    if _channel and not _channel.is_closed:
        await _channel.close()
    if _connection and not _connection.is_closed:
        await _connection.close()
    
    # Create new connection
    _connection = await connect_robust(RABBITMQ_URL)
    _channel = await _connection.channel()
    
    # Declare topic exchange
    _exchange = await _channel.declare_exchange(
        EXCHANGE_NAME,
        ExchangeType.TOPIC,
        durable=True
    )
    
    logger.info(f"Connected to RabbitMQ and declared exchange: {EXCHANGE_NAME}")
    return _connection, _channel, _exchange


async def get_rabbitmq_connection() -> Tuple[AbstractConnection, AbstractChannel, AbstractExchange]:
    """
    Get or create RabbitMQ connection, channel, and exchange with circuit breaker protection.
    Creates connection if it doesn't exist or is closed.
    
    Returns:
        Tuple of (connection, channel, exchange)
        
    Raises:
        CircuitBreakerError: If circuit breaker is open
    """
    breaker = get_rabbitmq_circuit_breaker()

    # pybreaker has a call_async method in some versions, but it relies on a missing
    try:
        if hasattr(breaker, 'current_state') and breaker.current_state == 'open':
            raise CircuitBreakerError(
                f"Circuit breaker '{getattr(breaker, 'name', 'rabbitmq')}' is OPEN",
                getattr(breaker, 'name', 'rabbitmq')
            )

        result = await _get_rabbitmq_connection_internal()
        if hasattr(breaker, 'call'):
            breaker.call(lambda: None)
        return result
    except CircuitBreakerError:
        raise
    except Exception as e:
        if hasattr(breaker, 'call'):
            breaker.call(lambda: (_ for _ in ()).throw(type(e)(str(e))))
        logger.error(f"Failed to establish RabbitMQ connection: {e}")
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=0.1, max=2),
    reraise=True
)
async def _publish_to_rabbitmq(exchange: AbstractExchange, routing_key: str, payload: bytes, event_id: str) -> None:
    """
    Internal function to publish to RabbitMQ exchange with retry logic.
    
    Args:
        exchange: RabbitMQ exchange instance
        routing_key: Routing key for the message
        payload: JSON-encoded payload bytes
        event_id: Event ID for message correlation
        
    Raises:
        Exception: If publish fails after retries
    """
    message = Message(
        payload,
        delivery_mode=DeliveryMode.PERSISTENT,
        message_id=event_id,
        content_type="application/json"
    )
    await exchange.publish(message, routing_key=routing_key)


async def publish_achievement_event(rabbitmq_url: str, payload: dict) -> str:
    """
    Publish achievement unlocked event to RabbitMQ.
    
    Args:
        rabbitmq_url: RabbitMQ connection URL (kept for backward compatibility, but uses RABBITMQ_URL env var)
        payload: Dictionary containing achievement data
        
    Returns:
        eventId: UUID4 string of the published event
        
    Raises:
        Exception: If publish fails after retries
    """
    event_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    
    event = {
        "eventId": event_id,
        "eventType": "achievement.unlocked",
        "timestamp": timestamp,
        "data": payload
    }
    
    payload_bytes = json.dumps(event).encode('utf-8')
    
    breaker = get_rabbitmq_circuit_breaker()
    
    async def _publish_internal():
        """Internal publish function wrapped by circuit breaker."""
        # Get connection, channel, and exchange
        connection, channel, exchange = await get_rabbitmq_connection()
        
        # Publish to exchange with retry logic
        await _publish_to_rabbitmq(exchange, ROUTING_KEY, payload_bytes, event_id)
        
        logger.info(f"Successfully published achievement event: {event_id} to exchange {EXCHANGE_NAME} with routing key {ROUTING_KEY}")
        return event_id
    
    try:
        if hasattr(breaker, 'current_state') and breaker.current_state == 'open':
            raise CircuitBreakerError(
                f"Circuit breaker '{getattr(breaker, 'name', 'rabbitmq')}' is OPEN",
                getattr(breaker, 'name', 'rabbitmq')
            )

        result = await _publish_internal()
        if hasattr(breaker, 'call'):
            breaker.call(lambda: None)
        return result
    except CircuitBreakerError as e:
        logger.error(f"Circuit breaker is open, cannot publish achievement event: {e}")
        raise
    except Exception as e:
        if hasattr(breaker, 'call'):
            breaker.call(lambda: (_ for _ in ()).throw(type(e)(str(e))))
        logger.error(f"Failed to publish achievement event {event_id}: {e}")
        raise
