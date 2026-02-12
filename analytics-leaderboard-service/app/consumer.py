"""RabbitMQ consumer for processing achievement events."""
import asyncio
import json
import os
import signal
from typing import Dict, Any, Optional, Tuple
from aio_pika import connect_robust, Message, DeliveryMode, ExchangeType
from aio_pika.abc import AbstractConnection, AbstractChannel, AbstractExchange, AbstractQueue, AbstractIncomingMessage
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from loguru import logger
from sqlalchemy.exc import OperationalError, DatabaseError

from app.db import async_sessionmaker
from app.logic import apply_achievement
from app.idempotency import is_processed, mark_processed

# Load environment variables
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
QUEUE_NAME = "achievements.queue"
ROUTING_KEY = "achievement.unlocked"
DLX_NAME = "fitness-events-dlx"
DLQ_NAME = "achievements-dlq"
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "5"))

# Metrics
metrics = {
    "processed": 0,
    "errors": 0,
    "skipped": 0,
    "dlq": 0
}

# Global state
_connection: Optional[AbstractConnection] = None
_channel: Optional[AbstractChannel] = None
_exchange: Optional[AbstractExchange] = None
_dlx: Optional[AbstractExchange] = None
_queue: Optional[AbstractQueue] = None
_dlq: Optional[AbstractQueue] = None
shutdown_event = asyncio.Event()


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
            client_properties={"connection_name": "analytics-leaderboard-consumer"}
        )
        _channel = await _connection.channel()
        
        # Set prefetch count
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
        # "leaderboard-trace": A copy of what THIS service receives
        _shadow_queue = await _channel.declare_queue(
            "leaderboard-trace",
            durable=True,
            arguments={"x-max-length": 50}
        )
        await _shadow_queue.bind(_exchange, routing_key=ROUTING_KEY)
        logger.info("Created 'leaderboard-trace' shadow queue")
        # ------------------------
        
        logger.info(
            f"RabbitMQ setup complete: exchange={EXCHANGE_NAME}, queue={QUEUE_NAME}, "
            f"routing_key={ROUTING_KEY}, dlq={DLQ_NAME}"
        )
        
        return _connection, _channel, _exchange, _queue
        
    except Exception as e:
        logger.error(f"Failed to setup RabbitMQ: {e}")
        raise


@retry(
    stop=stop_after_attempt(MAX_RETRIES),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((OperationalError, DatabaseError)),
    reraise=True
)
async def process_achievement_with_retry(session, event_data: Dict[str, Any]) -> None:
    """
    Process achievement with retry logic for transient DB errors.
    
    Args:
        session: Database session
        event_data: Achievement event data
    """
    await apply_achievement(session, event_data)


async def push_to_dlq(original_message: Dict[str, Any], error: Exception) -> None:
    """
    Push failed message to Dead Letter Queue.
    
    Args:
        original_message: Original message that failed
        error: Exception that caused the failure
    """
    try:
        dlq_payload = {
            "original_message": original_message,
            "error": str(error),
            "retries_exhausted": True
        }
        
        dlq_message = Message(
            json.dumps(dlq_payload).encode('utf-8'),
            delivery_mode=DeliveryMode.PERSISTENT,
            content_type="application/json"
        )
        
        await _dlx.publish(dlq_message, routing_key=ROUTING_KEY)
        
        metrics["dlq"] += 1
        logger.error(f"Pushed message to DLQ queue '{DLQ_NAME}': {error}")
    except Exception as e:
        logger.critical(f"Failed to push to DLQ: {e}")


async def process_message(message: AbstractIncomingMessage) -> None:
    """
    Process a single message from the queue.
    
    Args:
        message: RabbitMQ message object
    """
    try:
        # Parse payload JSON
        body = message.body.decode('utf-8')
        event = json.loads(body)
        event_type = event.get("eventType")
        event_id = event.get("eventId")
        
        if not event_id:
            logger.warning(f"Message has no eventId")
            await message.ack()
            return

        # --- DEMO LOGGING ---
        print(f"\n{'='*50}")
        print(f"<<< [DEMO] ANALYTICS LEADERBOARD CONSUMED EVENT")
        print(f"<<< Event ID: {event_id}")
        print(f"<<< Type: {event_type}")
        print(f"<<< Message ID: {message.message_id}")
        print(f"{'='*50}\n")
        # --------------------
        
        # Filter: only process "achievement.unlocked" events
        if event_type != "achievement.unlocked":
            logger.debug(f"Skipping event {event_id} with type {event_type}")
            metrics["skipped"] += 1
            await message.ack()
            return
        
        # Check idempotency and process
        async with async_sessionmaker() as session:
            try:
                if await is_processed(event_id):
                    logger.info(f"Event {event_id} already processed, skipping")
                    metrics["skipped"] += 1
                    await message.ack()
                    return
                
                # Get event data
                event_data = event.get("data", {})
                if not event_data:
                    logger.warning(f"Event {event_id} has no data field")
                    await message.ack()
                    return
                
                # Process achievement with retry logic
                try:
                    await process_achievement_with_retry(session, event_data)
                    
                    # Mark as processed
                    await mark_processed(event_id)
                    
                    # Commit transaction
                    await session.commit()
                    
                    # ACK the message
                    await message.ack()
                    
                    metrics["processed"] += 1
                    logger.info(f"Successfully processed achievement event {event_id}")
                    
                except (OperationalError, DatabaseError) as db_error:
                    # Transient DB error - retry logic should have handled this
                    # If we're here, retries were exhausted
                    logger.error(f"DB error after {MAX_RETRIES} retries for event {event_id}: {db_error}")
                    await session.rollback()
                    
                    # Push to DLQ
                    await push_to_dlq(event, db_error)
                    
                    # ACK to remove from queue
                    await message.ack()
                    
                    metrics["errors"] += 1
                    
                except Exception as e:
                    # Other errors
                    logger.error(f"Error processing event {event_id}: {e}")
                    await session.rollback()
                    metrics["errors"] += 1
                    # ACK to prevent reprocessing
                    await message.ack()
                    
            except Exception as e:
                logger.error(f"Unexpected error in session for event {event_id}: {e}")
                metrics["errors"] += 1
                await message.ack()
                
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON for message: {e}")
        metrics["errors"] += 1
        await message.ack()
    except Exception as e:
        logger.error(f"Unexpected error processing message: {e}")
        metrics["errors"] += 1
        await message.ack()


async def consume_messages() -> None:
    """Main consumer loop."""
    global _connection, _channel, _exchange, _queue
    
    try:
        # Setup RabbitMQ
        _connection, _channel, _exchange, _queue = await setup_rabbitmq()
        
        logger.info(f"Starting consumer for queue '{QUEUE_NAME}' with routing key '{ROUTING_KEY}'")
        
        # Start consuming messages
        async with _queue.iterator() as queue_iter:
            async for message in queue_iter:
                if shutdown_event.is_set():
                    logger.info("Shutdown signal received, stopping consumer")
                    break
                
                try:
                    await process_message(message)
                except asyncio.CancelledError:
                    logger.info("Consumer loop cancelled, shutting down gracefully")
                    break
                except Exception as e:
                    logger.error(f"Error in consumer loop: {e}")
                    await asyncio.sleep(1)
                
    except Exception as e:
        logger.critical(f"Fatal error in consumer: {e}")
        raise
    finally:
        if _channel and not _channel.is_closed:
            await _channel.close()
        if _connection and not _connection.is_closed:
            await _connection.close()
        logger.info("Consumer stopped")


def log_metrics() -> None:
    """Log current metrics."""
    logger.info(
        f"Metrics - Processed: {metrics['processed']}, "
        f"Errors: {metrics['errors']}, "
        f"Skipped: {metrics['skipped']}, "
        f"DLQ: {metrics['dlq']}"
    )


async def run_consumer() -> None:
    """Run the consumer with graceful shutdown."""
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, initiating graceful shutdown...")
        shutdown_event.set()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start consumer task
        consumer_task = asyncio.create_task(consume_messages())
        
        # Log metrics periodically
        async def metrics_logger():
            while not shutdown_event.is_set():
                await asyncio.sleep(60)  # Log every minute
                log_metrics()
        
        metrics_task = asyncio.create_task(metrics_logger())
        
        # Wait for shutdown
        await shutdown_event.wait()
        
        # Cancel tasks
        consumer_task.cancel()
        metrics_task.cancel()
        
        # Wait for tasks to finish
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
        
        try:
            await metrics_task
        except asyncio.CancelledError:
            pass
        
        # Final metrics log
        log_metrics()
        logger.info("Consumer shutdown complete")
        
    except Exception as e:
        logger.critical(f"Error in run_consumer: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(run_consumer())
