"""RabbitMQ consumer for processing notification events."""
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
from app.logic import persist_notification, send_and_update
from app.idempotency import is_processed, mark_processed
from app.models import Notification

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
QUEUE_WORKOUTS = "notifications.workouts.queue"
QUEUE_ACHIEVEMENTS = "notifications.achievements.queue"
ROUTING_KEY_WORKOUTS = "workout.recorded"
ROUTING_KEY_ACHIEVEMENTS = "achievement.unlocked"
DLX_NAME = "fitness-events-dlx"
DLQ_NAME = "notifications-dlq"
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
_queue_workouts: Optional[AbstractQueue] = None
_queue_achievements: Optional[AbstractQueue] = None
_dlq: Optional[AbstractQueue] = None
shutdown_event = asyncio.Event()


async def setup_rabbitmq() -> Tuple[AbstractConnection, AbstractChannel, AbstractExchange, AbstractQueue, AbstractQueue]:
    """
    Set up RabbitMQ connection, exchanges, and queues.
    
    Returns:
        Tuple of (connection, channel, exchange, queue_workouts, queue_achievements)
    """
    global _connection, _channel, _exchange, _dlx, _queue_workouts, _queue_achievements, _dlq
    
    try:
        # Connect to RabbitMQ
        _connection = await connect_robust(
            RABBITMQ_URL,
            client_properties={"connection_name": "notification-consumer"}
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
        # Bind DLQ to DLX with both routing keys
        await _dlq.bind(_dlx, routing_key=ROUTING_KEY_WORKOUTS)
        await _dlq.bind(_dlx, routing_key=ROUTING_KEY_ACHIEVEMENTS)
        
        # Declare workouts queue with DLX configuration
        _queue_workouts = await _channel.declare_queue(
            QUEUE_WORKOUTS,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_NAME,
                "x-dead-letter-routing-key": ROUTING_KEY_WORKOUTS
            }
        )
        await _queue_workouts.bind(_exchange, routing_key=ROUTING_KEY_WORKOUTS)
        
        # Declare achievements queue with DLX configuration
        _queue_achievements = await _channel.declare_queue(
            QUEUE_ACHIEVEMENTS,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_NAME,
                "x-dead-letter-routing-key": ROUTING_KEY_ACHIEVEMENTS
            }
        )
        await _queue_achievements.bind(_exchange, routing_key=ROUTING_KEY_ACHIEVEMENTS)

        # --- DEMO TRACE QUEUE (Global) ---
        # Create a queue that catches ALL messages for the instructor to inspect in the UI
        _trace_queue = await _channel.declare_queue(
            "demo-trace-queue",
            durable=True,
            arguments={"x-max-length": 50}
        )
        await _trace_queue.bind(_exchange, routing_key="#")
        
        # --- SERVICE-SPECIFIC SHADOW QUEUE ---
        # "notifications-trace": A copy of what THIS service receives
        _shadow_queue = await _channel.declare_queue(
            "notifications-trace",
            durable=True,
            arguments={"x-max-length": 50}
        )
        # Bind exactly like the real queues
        await _shadow_queue.bind(_exchange, routing_key=ROUTING_KEY_WORKOUTS)
        await _shadow_queue.bind(_exchange, routing_key=ROUTING_KEY_ACHIEVEMENTS)
        logger.info("Created 'notifications-trace' shadow queue")
        # ------------------------
        
        logger.info(
            f"RabbitMQ setup complete: exchange={EXCHANGE_NAME}, "
            f"queues=[{QUEUE_WORKOUTS}, {QUEUE_ACHIEVEMENTS}], dlq={DLQ_NAME}"
        )
        
        return _connection, _channel, _exchange, _queue_workouts, _queue_achievements
        
    except Exception as e:
        logger.error(f"Failed to setup RabbitMQ: {e}")
        raise


@retry(
    stop=stop_after_attempt(MAX_RETRIES),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((OperationalError, DatabaseError)),
    reraise=True
)
async def process_notification_with_retry(session, notification_dict: Dict[str, Any]) -> None:
    """
    Process notification with retry logic for transient DB errors.
    
    Args:
        session: Database session
        notification_dict: Notification dictionary
    """
    await persist_notification(session, notification_dict)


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
        
        # Determine routing key based on event type
        event_type = original_message.get("eventType", "")
        routing_key = ROUTING_KEY_WORKOUTS if "workout" in event_type else ROUTING_KEY_ACHIEVEMENTS
        
        dlq_message = Message(
            json.dumps(dlq_payload).encode('utf-8'),
            delivery_mode=DeliveryMode.PERSISTENT,
            content_type="application/json"
        )
        
        await _dlx.publish(dlq_message, routing_key=routing_key)
        
        metrics["dlq"] += 1
        logger.error(f"Pushed message to DLQ queue '{DLQ_NAME}': {error}")
    except Exception as e:
        logger.critical(f"Failed to push to DLQ: {e}")


def decide_channel(event_data: Dict[str, Any]) -> str:
    """
    Decide notification channel based on event data.
    
    Args:
        event_data: Event data dictionary
        
    Returns:
        Channel name ('email' if userEmail exists, otherwise 'console')
    """
    if "userEmail" in event_data:
        return "email"
    return "console"


def build_notification_payload(event: Dict[str, Any], channel: str) -> Dict[str, Any]:
    """
    Build notification payload from event.
    
    Args:
        event: Event dictionary
        channel: Notification channel
        
    Returns:
        Notification dictionary
    """
    event_data = event.get("data", {})
    
    # Build base notification payload
    notification_payload = {
        "user_id": str(event_data.get("userId", "")),
        "event_type": event.get("eventType", "unknown"),
        "channel": channel,
        "payload": {
            **event_data,  # Include all event data
            "eventId": event.get("eventId"),
            "eventType": event.get("eventType"),
            "timestamp": event.get("timestamp")
        }
    }
    
    # Add email-specific fields if channel is email
    if channel == "email" and "userEmail" in event_data:
        notification_payload["payload"]["to"] = event_data["userEmail"]
        notification_payload["payload"]["subject"] = event_data.get("subject", "Notification")
        notification_payload["payload"]["body"] = event_data.get("message", event_data.get("body", "You have a new notification"))
    
    return notification_payload


async def process_message(message: AbstractIncomingMessage, queue_name: str) -> None:
    """
    Process a single message from the queue.
    
    Args:
        message: RabbitMQ message object
        queue_name: Name of the queue the message came from
    """
    try:
        # Parse payload JSON
        body = message.body.decode('utf-8')
        event = json.loads(body)
        event_id = event.get("eventId")
        
        if not event_id:
            logger.warning(f"Message from queue {queue_name} has no eventId")
            await message.ack()
            return
            logger.warning(f"Message from queue {queue_name} has no eventId")
            await message.ack()
            return
        
        # --- DEMO LOGGING ---
        print(f"\n{'='*50}")
        print(f"<<< [DEMO] NOTIFICATION SERVICE CONSUMED EVENT")
        print(f"<<< Event ID: {event_id}")
        print(f"<<< Queue: {queue_name}")
        print(f"<<< Event Type: {event.get('eventType', 'unknown')}")
        print(f"{'='*50}\n")
        # --------------------
        
        # Check idempotency
        async with async_sessionmaker() as session:
            try:
                if await is_processed(session, event_id):
                    logger.info(f"Event {event_id} already processed, skipping")
                    metrics["skipped"] += 1
                    await message.ack()
                    return
                
                # Decide channel
                event_data = event.get("data", {})
                channel = decide_channel(event_data)
                
                # Build notification payload
                notification_dict = build_notification_payload(event, channel)
                
                # Persist notification with retry logic
                try:
                    await process_notification_with_retry(session, notification_dict)
                    await session.flush()  # Flush to get the notification_id
                    
                    # Fetch the persisted notification using user_id and event_type
                    from sqlalchemy import select
                    result = await session.execute(
                        select(Notification)
                        .where(Notification.user_id == notification_dict["user_id"])
                        .where(Notification.event_type == notification_dict["event_type"])
                        .where(Notification.status == "pending")
                        .order_by(Notification.created_at.desc())
                        .limit(1)
                    )
                    notification_row = result.scalar_one_or_none()
                    
                    if notification_row:
                        # Attempt to send immediately
                        send_success = await send_and_update(session, notification_row)
                        await session.commit()
                        
                        if not send_success:
                            logger.warning(f"Notification {notification_row.notification_id} failed to send")
                    else:
                        logger.error(f"Could not find persisted notification for event {event_id}")
                    
                    # Mark event as processed
                    await mark_processed(session, event_id)
                    await session.commit()
                    
                    # ACK the message
                    await message.ack()
                    
                    metrics["processed"] += 1
                    logger.info(f"Successfully processed event {event_id} from queue {queue_name}")
                    
                    # Broadcast WebSocket event if notification was created
                    if notification_row and notification_row.status == "sent":
                        try:
                            from app.websocket_manager import manager
                            import time
                            
                            # Extract message and title from payload
                            payload = notification_row.payload if isinstance(notification_row.payload, dict) else {}
                            message_text = payload.get("message", "You have a new notification")
                            title = payload.get("title", "Notification")
                            
                            await manager.broadcast({
                                "eventType": notification_row.event_type,
                                "type": "notification",  # Add type for ToastContainer
                                "data": {
                                    "notification_id": notification_row.notification_id,
                                    "userId": notification_row.user_id,  # Use userId for frontend
                                    "user_id": notification_row.user_id,
                                    "channel": notification_row.channel,
                                    "status": notification_row.status,
                                    "message": message_text,
                                    "title": title,
                                    "payload": payload
                                },
                                "timestamp": time.time()
                            })
                            logger.info(f"Broadcasted notification {notification_row.notification_id} via WebSocket")
                        except Exception as ws_error:
                            logger.warning(f"Failed to broadcast WebSocket event: {ws_error}")
                    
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
        logger.error(f"Failed to parse JSON for message from queue {queue_name}: {e}")
        metrics["errors"] += 1
        await message.ack()
    except Exception as e:
        logger.error(f"Unexpected error processing message from queue {queue_name}: {e}")
        metrics["errors"] += 1
        await message.ack()


async def consume_from_queue(queue: AbstractQueue, queue_name: str) -> None:
    """
    Consume messages from a specific queue.
    
    Args:
        queue: RabbitMQ queue to consume from
        queue_name: Name of the queue for logging
    """
    try:
        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                if shutdown_event.is_set():
                    logger.info(f"Shutdown signal received, stopping consumer for {queue_name}")
                    break
                
                try:
                    await process_message(message, queue_name)
                except asyncio.CancelledError:
                    logger.info(f"Consumer loop cancelled for {queue_name}, shutting down gracefully")
                    break
                except Exception as e:
                    logger.error(f"Error in consumer loop for {queue_name}: {e}")
                    await asyncio.sleep(1)
    except Exception as e:
        logger.error(f"Error consuming from {queue_name}: {e}")
        raise


async def consume_messages() -> None:
    """Main consumer loop."""
    global _connection, _channel, _exchange, _queue_workouts, _queue_achievements
    
    try:
        # Setup RabbitMQ
        _connection, _channel, _exchange, _queue_workouts, _queue_achievements = await setup_rabbitmq()
        
        logger.info(
            f"Starting consumers for queues: [{QUEUE_WORKOUTS}, {QUEUE_ACHIEVEMENTS}]"
        )
        
        # Consume from both queues concurrently
        await asyncio.gather(
            consume_from_queue(_queue_workouts, QUEUE_WORKOUTS),
            consume_from_queue(_queue_achievements, QUEUE_ACHIEVEMENTS),
            return_exceptions=True
        )
                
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
