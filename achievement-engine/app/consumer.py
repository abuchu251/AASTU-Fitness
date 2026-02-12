"""RabbitMQ consumer for processing workout events."""
import os
import json
import asyncio
from typing import Dict, Optional, Tuple
from aio_pika import connect_robust, Message, DeliveryMode, ExchangeType
from aio_pika.abc import AbstractConnection, AbstractChannel, AbstractExchange, AbstractQueue, AbstractIncomingMessage
from sqlalchemy.ext.asyncio import AsyncSession
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from .db import async_session_maker
from .idempotency import is_processed, mark_processed
from .logic import evaluate_for_achievements
from .models import Achievement
from .events import publish_achievement_event

load_dotenv()

# Configuration from environment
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
QUEUE_NAME = "workouts.queue"
ROUTING_KEY = "workout.recorded"
DLX_NAME = "fitness-events-dlx"
DLQ_NAME = "workouts-dlq"
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "5"))

# Counters for metrics
_counters = {
    "processed": 0,
    "skipped": 0,
    "errors": 0
}

# Global connection
_connection: Optional[AbstractConnection] = None
_channel: Optional[AbstractChannel] = None
_exchange: Optional[AbstractExchange] = None
_dlx: Optional[AbstractExchange] = None
_queue: Optional[AbstractQueue] = None
_dlq: Optional[AbstractQueue] = None


async def setup_rabbitmq() -> Tuple[AbstractConnection, AbstractChannel, AbstractExchange, AbstractQueue]:
    """
    Set up RabbitMQ connection, exchanges, and queues.
    
    Returns:
        Tuple of (connection, channel, exchange, queue)
    """
    global _connection, _channel, _exchange, _dlx, _queue, _dlq
    
    try:
        # Connect to RabbitMQ
        _connection = await connect_robust(
            RABBITMQ_URL,
            client_properties={"connection_name": "achievement-engine-consumer"}
        )
        _channel = await _connection.channel()
        
        # Set prefetch count to process one message at a time
        await _channel.set_qos(prefetch_count=10)
        
        # Declare main exchange (topic exchange)
        _exchange = await _channel.declare_exchange(
            EXCHANGE_NAME,
            ExchangeType.TOPIC,
            durable=True
        )
        
        # Declare Dead Letter Exchange
        _dlx = await _channel.declare_exchange(
            DLX_NAME,
            ExchangeType.TOPIC,
            durable=True
        )
        
        # Declare Dead Letter Queue
        _dlq = await _channel.declare_queue(
            DLQ_NAME,
            durable=True
        )
        await _dlq.bind(_dlx, routing_key=ROUTING_KEY)
        
        # Declare main queue with DLX configuration
        _queue = await _channel.declare_queue(
            QUEUE_NAME,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_NAME,
                "x-dead-letter-routing-key": ROUTING_KEY
            }
        )
        
        # Bind queue to exchange with routing key
        await _queue.bind(_exchange, routing_key=ROUTING_KEY)
        
        # --- SERVICE-SPECIFIC SHADOW QUEUE ---
        # "achievements-trace": A copy of what THIS service receives
        _shadow_queue = await _channel.declare_queue(
            "achievements-trace",
            durable=True,
            arguments={"x-max-length": 50}
        )
        await _shadow_queue.bind(_exchange, routing_key=ROUTING_KEY)
        logger.info("Created 'achievements-trace' shadow queue")
        # ------------------------
        
        logger.info(
            f"RabbitMQ setup complete: exchange={EXCHANGE_NAME}, queue={QUEUE_NAME}, "
            f"routing_key={ROUTING_KEY}, dlq={DLQ_NAME}"
        )
        
        return _connection, _channel, _exchange, _queue
        
    except Exception as e:
        logger.error(f"Failed to setup RabbitMQ: {e}")
        raise


async def _process_message(message: AbstractIncomingMessage) -> None:
    """
    Process a single message from RabbitMQ queue.
    
    Raises exception on failure to enable retry logic.
    
    Args:
        message: RabbitMQ message object
        
    Raises:
        Exception: If message processing fails
    """
    # Parse message payload
    try:
        body = message.body.decode('utf-8')
        event = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"Failed to decode message body: {e}")
    
    # Extract eventId and eventType
    event_id = event.get("eventId")
    
    event_type = event.get("eventType")
    
    if not event_id:
        raise ValueError(f"Message missing eventId")
    
    if event_type != "workout.recorded":
        raise ValueError(
            f"Message has unexpected eventType: {event_type}, expected: workout.recorded"
        )
    
    logger.debug(f"Processing event {event_id} from message {message.message_id}")

    # --- DEMO LOGGING ---
    print(f"\n{'='*50}")
    print(f"<<< [DEMO] ACHIEVEMENT ENGINE CONSUMED EVENT")
    print(f"<<< Event ID: {event_id}")
    print(f"<<< Type: {event_type}")
    print(f"<<< Message ID: {message.message_id}")
    print(f"{'='*50}\n")
    # --------------------
    
    # Acquire DB session
    async with async_session_maker() as session:
        # Check idempotency
        if await is_processed(session, event_id):
            logger.info(f"Event {event_id} already processed, skipping")
            _counters["skipped"] += 1
            await message.ack()
            return
        
        # Evaluate achievements
        workout_data = event.get("data", {})
        candidate_achievements = await evaluate_for_achievements(session, workout_data)
        
        # Persist achievements if any
        persisted_achievements = []
        if candidate_achievements:
            # Extract eventId from workout data if present
            workout_event_id = workout_data.get('eventId')
            
            for candidate in candidate_achievements:
                achievement = Achievement(
                    achievement_id=candidate["achievementId"],
                    user_id=candidate["userId"],
                    event_id=workout_event_id,  # Pass eventId from workout
                    type=candidate["type"],
                    level=candidate["level"],
                    points=candidate["points"],
                    reason=candidate.get("reason"),
                    is_provisional=candidate.get("is_provisional", False)  # Mark as provisional if needed
                )
                session.add(achievement)
                # Include eventId in persisted achievement for leaderboard service
                candidate["eventId"] = workout_event_id
                persisted_achievements.append(candidate)
                logger.info(
                    f"Persisting achievement {candidate['type']} for user {candidate['userId']} "
                    f"(event: {workout_event_id or 'global'}, provisional: {candidate.get('is_provisional', False)})"
                )
            
            await session.commit()
            logger.info(f"Committed {len(persisted_achievements)} achievement(s)")
        
        # Publish achievement events
        for achievement in persisted_achievements:
            try:
                await publish_achievement_event(RABBITMQ_URL, achievement)
            except Exception as e:
                logger.error(f"Failed to publish achievement event: {e}")
                # Continue processing other achievements
        
        # Mark event as processed
        await mark_processed(session, event_id)
        await session.commit()
    
    # Acknowledge message
    await message.ack()
    _counters["processed"] += 1
    logger.info(f"Successfully processed event {event_id}")


async def _send_to_dlq(
    channel: AbstractChannel,
    original_payload: str,
    error: Exception,
    message_id: str
) -> None:
    """
    Send failed message to Dead Letter Queue.
    
    Args:
        channel: RabbitMQ channel
        original_payload: Original message payload
        error: Exception that caused the failure
        message_id: Original message ID
    """
    try:
        dlq_payload = {
            "original_payload": original_payload,
            "error": str(error),
            "error_type": type(error).__name__,
            "original_msg_id": message_id,
            "queue": QUEUE_NAME,
            "routing_key": ROUTING_KEY
        }
        
        dlq_message = Message(
            json.dumps(dlq_payload).encode('utf-8'),
            delivery_mode=DeliveryMode.PERSISTENT,
            content_type="application/json"
        )
        
        await _dlx.publish(dlq_message, routing_key=ROUTING_KEY)
        logger.warning(f"Sent message {message_id} to DLQ: {DLQ_NAME}")
    except Exception as e:
        logger.error(f"Failed to send message to DLQ: {e}")


@retry(
    stop=stop_after_attempt(MAX_RETRIES),
    wait=wait_exponential(multiplier=1, min=0.1, max=2),
    reraise=True
)
async def _process_message_with_retry(message: AbstractIncomingMessage) -> None:
    """
    Process message with retry logic using tenacity.
    
    Args:
        message: RabbitMQ message object
        
    Raises:
        Exception: If all retry attempts fail
    """
    await _process_message(message)


async def consume_workout_events() -> None:
    """
    Main consumer loop that reads from RabbitMQ and processes workout events.
    
    Implements:
    - Queue and exchange management
    - Message processing with retry logic
    - Dead Letter Queue for failed messages
    - Graceful shutdown handling
    - Structured logging with counters
    """
    global _connection, _channel, _exchange, _queue
    
    try:
        # Setup RabbitMQ
        _connection, _channel, _exchange, _queue = await setup_rabbitmq()
        
        logger.info(
            f"Starting consumer: queue={QUEUE_NAME}, routing_key={ROUTING_KEY}, max_retries={MAX_RETRIES}"
        )
        
        # Start consuming messages
        async with _queue.iterator() as queue_iter:
            async for message in queue_iter:
                try:
                    # Extract original payload for DLQ
                    original_payload = message.body.decode('utf-8')
                    message_id = message.message_id or str(message.delivery_tag)
                    
                    # Process with retry
                    try:
                        await _process_message_with_retry(message)
                    except Exception as process_error:
                        # Retries exhausted, send to DLQ
                        logger.error(
                            f"Retries exhausted for message {message_id}, sending to DLQ: {process_error}"
                        )
                        _counters["errors"] += 1
                        try:
                            await _send_to_dlq(_channel, original_payload, process_error, message_id)
                            # Acknowledge original message after sending to DLQ
                            await message.ack()
                        except Exception as dlq_error:
                            logger.error(f"Failed to send to DLQ: {dlq_error}")
                            # Reject message and requeue if DLQ fails
                            await message.nack(requeue=True)
                
                except asyncio.CancelledError:
                    logger.info("Consumer loop cancelled, shutting down gracefully")
                    break
                except Exception as e:
                    logger.error(f"Unexpected error processing message: {e}")
                    _counters["errors"] += 1
                    # Try to send to DLQ
                    try:
                        original_payload = message.body.decode('utf-8')
                        message_id = message.message_id or str(message.delivery_tag)
                        await _send_to_dlq(_channel, original_payload, e, message_id)
                        await message.ack()
                    except Exception as dlq_error:
                        logger.error(f"Failed to send to DLQ: {dlq_error}")
                        await message.nack(requeue=True)
                
    except KeyboardInterrupt:
        logger.info("Consumer stopped by user (KeyboardInterrupt)")
    except Exception as e:
        logger.error(f"Fatal error in consumer: {e}")
        raise
    finally:
        # Graceful shutdown
        if _channel and not _channel.is_closed:
            try:
                await _channel.close()
                logger.info("RabbitMQ channel closed")
            except Exception as e:
                logger.warning(f"Error closing RabbitMQ channel: {e}")
        
        if _connection and not _connection.is_closed:
            try:
                await _connection.close()
                logger.info("RabbitMQ connection closed")
            except Exception as e:
                logger.warning(f"Error closing RabbitMQ connection: {e}")
        
        # Log final counters
        logger.info(
            f"Consumer shutdown complete. Counters: processed={_counters['processed']}, "
            f"skipped={_counters['skipped']}, errors={_counters['errors']}"
        )
