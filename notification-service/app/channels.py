"""Notification channel implementations."""
import os
from typing import Dict, Any, Callable, Awaitable
from loguru import logger
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Email configuration from environment
EMAIL_FROM = os.getenv("EMAIL_FROM", "no-reply@example.com")


async def send_console(notification: Dict[str, Any]) -> bool:
    """
    Send a notification to the console (for logging/debugging).
    
    Args:
        notification: Dictionary containing notification data with fields:
            - notification_id: Unique notification identifier
            - user_id: User ID
            - event_type: Type of event
            - payload: Notification payload data
            - channel: Notification channel
            - status: Notification status
            
    Returns:
        True if notification was logged successfully
    """
    try:
        logger.info(
            f"Console Notification [{notification.get('notification_id', 'unknown')}]: "
            f"User={notification.get('user_id')}, "
            f"Type={notification.get('event_type')}, "
            f"Payload={notification.get('payload')}"
        )
        return True
    except Exception as e:
        logger.error(f"Error sending console notification: {e}")
        return False


async def send_email(notification: Dict[str, Any], smtp_config: Dict[str, Any] = None) -> bool:
    """
    Send an email notification.
    
    This is a placeholder implementation for demonstration purposes.
    In production, this should be replaced with a real email provider
    (e.g., SendGrid, AWS SES, Mailgun) or a proper SMTP implementation.
    
    Args:
        notification: Dictionary containing notification data with fields:
            - notification_id: Unique notification identifier
            - user_id: User ID
            - event_type: Type of event
            - payload: Notification payload data (should contain 'to', 'subject', 'body')
            - channel: Notification channel
        smtp_config: Optional SMTP configuration dictionary with fields:
            - host: SMTP server host
            - port: SMTP server port
            - username: SMTP username
            - password: SMTP password
            - use_tls: Whether to use TLS
            
    Returns:
        True if email was sent successfully (or logged for demo), False otherwise
        
    Note:
        For coursework demo, this function logs the email and returns True.
        In production, implement actual email sending using aiosmtplib or an email service.
    """
    try:
        payload = notification.get("payload", {})
        to_email = payload.get("to") or notification.get("user_id")  # Fallback to user_id
        subject = payload.get("subject", "Notification")
        body = payload.get("body", payload.get("message", "You have a new notification"))
        
        # For demo purposes, log the email instead of actually sending
        logger.info(
            f"Email Notification [{notification.get('notification_id', 'unknown')}]: "
            f"To={to_email}, "
            f"From={EMAIL_FROM}, "
            f"Subject={subject}, "
            f"Body={body[:100]}..."  # Truncate body for logging
        )
        
        # TODO: Replace with actual email sending implementation
        # Example using aiosmtplib (commented out for demo):
        # import aiosmtplib
        # if smtp_config:
        #     await aiosmtplib.send(
        #         hostname=smtp_config.get("host", "smtp.gmail.com"),
        #         port=smtp_config.get("port", 587),
        #         username=smtp_config.get("username"),
        #         password=smtp_config.get("password"),
        #         use_tls=smtp_config.get("use_tls", True),
        #         sender=EMAIL_FROM,
        #         recipients=[to_email],
        #         message=f"Subject: {subject}\n\n{body}"
        #     )
        
        return True
    except Exception as e:
        logger.error(f"Error sending email notification: {e}")
        return False


# Channel dispatch mapping
CHANNELS: Dict[str, Callable[[Dict[str, Any]], Awaitable[bool]]] = {
    "console": send_console,
    "email": send_email,
}
