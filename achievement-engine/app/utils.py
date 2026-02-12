import json
import uuid
from datetime import datetime
from typing import Dict, Any
from loguru import logger


def parse_json_safe(data: str) -> Dict[str, Any]:
    """
    Safely parse JSON string.
    
    Args:
        data: JSON string to parse
        
    Returns:
        Parsed dictionary or empty dict on error
    """
    try:
        return json.loads(data)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON: {e}")
        return {}


def format_metadata(metadata: Dict[str, Any]) -> str:
    """
    Format metadata dictionary as JSON string.
    
    Args:
        metadata: Dictionary to format
        
    Returns:
        JSON string representation
    """
    try:
        return json.dumps(metadata) if metadata else None
    except Exception as e:
        logger.error(f"Failed to format metadata: {e}")
        return None


def now_iso() -> str:
    """
    Get current UTC datetime as ISO 8601 string with Z suffix.
    
    Returns:
        ISO 8601 formatted datetime string with Z suffix (e.g., "2024-01-01T12:00:00.000000Z")
    """
    return datetime.utcnow().isoformat() + "Z"


def uuid4_hex() -> str:
    """
    Generate a UUID4 and return it as a hexadecimal string (without hyphens).
    
    Returns:
        UUID4 as hexadecimal string (32 characters)
    """
    return uuid.uuid4().hex


def json_serial(obj):
    """
    JSON serializer for objects not serializable by default json code.
    
    Handles datetime objects by converting them to ISO format strings.
    
    Args:
        obj: Object to serialize
        
    Returns:
        Serialized representation of the object
        
    Raises:
        TypeError: If object type is not supported
    """
    if isinstance(obj, datetime):
        return obj.isoformat() + "Z"
    raise TypeError(f"Type {type(obj)} not serializable")

