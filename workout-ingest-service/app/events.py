import os
import json
import asyncio
import uuid
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from aio_pika import connect_robust, Message, DeliveryMode, ExchangeType
from aio_pika.abc import AbstractConnection, AbstractChannel, AbstractExchange
from dotenv import load_dotenv
from loguru import logger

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
ROUTING_KEY = "workout.recorded"

# Timeout configuration
RABBITMQ_CONNECTION_TIMEOUT = int(os.getenv("RABBITMQ_CONNECTION_TIMEOUT", "5"))  # 5 seconds
RABBITMQ_PUBLISH_TIMEOUT = int(os.getenv("RABBITMQ_PUBLISH_TIMEOUT", "5"))  # 5 seconds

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

    # Create new connection with timeout
    _connection = await asyncio.wait_for(
        connect_robust(
            RABBITMQ_URL,
            client_properties={"connection_name": "workout-ingest-publisher"}
        ),
        timeout=RABBITMQ_CONNECTION_TIMEOUT
    )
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
    # dependency in this project (raises NameError: gen is not defined). We therefore
    # avoid breaker.call_async and manually record success/failure via breaker.call.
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


async def publish_workout_event(workout: dict) -> str:
    """
    Publish workout event to RabbitMQ with retry logic and exponential backoff.
    
    Args:
        workout: Dictionary containing workout data
        
    Returns:
        eventId: UUID4 string of the published event
    """
    event_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    
    event = {
        "eventId": event_id,
        "eventType": "workout.recorded",
        "timestamp": timestamp,
        "data": workout
    }
    
    payload = json.dumps(event).encode('utf-8')
    
    max_retries = 5
    base_delay = 0.1  # 100ms
    
    breaker = get_rabbitmq_circuit_breaker()

    async def _publish_internal():
        """Internal publish function wrapped by circuit breaker."""
        # Get connection, channel, and exchange
        _connection, _channel, exchange = await get_rabbitmq_connection()
        
        # Publish message to exchange with routing key
        message = Message(
            payload,
            delivery_mode=DeliveryMode.PERSISTENT,
            message_id=event_id,
            content_type="application/json"
        )
        
        # Publish with timeout
        await asyncio.wait_for(
            exchange.publish(message, routing_key=ROUTING_KEY),
            timeout=RABBITMQ_PUBLISH_TIMEOUT
        )
        
        logger.info(f"Successfully published workout event: {event_id} to exchange {EXCHANGE_NAME} with routing key {ROUTING_KEY}")
        
        # --- DEMO LOGGING ---
        print(f"\n{'='*50}")
        print(f">>> [DEMO] PUBLISHED WORKOUT EVENT")
        print(f">>> Event ID: {event_id}")
        print(f">>> Type: {workout.get('type', 'unknown')}")
        print(f">>> User ID: {workout.get('userId', 'unknown')}")
        print(f">>> Routing Key: {ROUTING_KEY}")
        print(f"{'='*50}\n")
        # --------------------

        return event_id
    
    for attempt in range(max_retries):
        try:
            if hasattr(breaker, 'current_state') and breaker.current_state == 'open':
                raise CircuitBreakerError(
                    f"Circuit breaker '{getattr(breaker, 'name', 'rabbitmq')}' is OPEN",
                    getattr(breaker, 'name', 'rabbitmq')
                )

            event_id_result = await _publish_internal()
            if hasattr(breaker, 'call'):
                breaker.call(lambda: None)
            return event_id_result
            
        except CircuitBreakerError as e:
            logger.error(f"Circuit breaker is open, cannot publish workout event: {e}")
            raise
        except Exception as e:
            if hasattr(breaker, 'call'):
                breaker.call(lambda: (_ for _ in ()).throw(type(e)(str(e))))
            logger.warning(
                f"Failed to publish workout event (attempt {attempt + 1}/{max_retries}): {e}"
            )
            
            if attempt < max_retries - 1:
                # Exponential backoff: delay = base_delay * (2 ^ attempt)
                delay = base_delay * (2 ** attempt)
                await asyncio.sleep(delay)
            else:
                logger.error(f"Failed to publish workout event after {max_retries} attempts: {e}")
                raise
