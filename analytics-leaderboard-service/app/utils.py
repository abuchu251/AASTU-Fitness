"""Utility functions for common operations."""
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict


def now_iso() -> str:
    """
    Get current timestamp in ISO 8601 format (UTC).
    
    Returns:
        ISO 8601 formatted timestamp string in UTC
    """
    return datetime.now(timezone.utc).isoformat()


def uuid4_hex() -> str:
    """
    Generate a UUID4 and return it as a hexadecimal string (without hyphens).
    
    Returns:
        UUID4 as hexadecimal string (32 characters)
    """
    return uuid.uuid4().hex


def json_dumps(obj: Any, **kwargs) -> str:
    """
    Serialize object to JSON string with sensible defaults.
    
    Args:
        obj: Object to serialize
        **kwargs: Additional arguments to pass to json.dumps
        
    Returns:
        JSON string representation of the object
    """
    default_kwargs = {
        "ensure_ascii": False,
        "indent": None,
        "separators": (",", ":")
    }
    default_kwargs.update(kwargs)
    return json.dumps(obj, **default_kwargs)


def json_loads(s: str, **kwargs) -> Any:
    """
    Deserialize JSON string to Python object.
    
    Args:
        s: JSON string to deserialize
        **kwargs: Additional arguments to pass to json.loads
        
    Returns:
        Deserialized Python object
    """
    return json.loads(s, **kwargs)


def safe_json_loads(s: str, default: Any = None) -> Any:
    """
    Safely deserialize JSON string, returning default on error.
    
    Args:
        s: JSON string to deserialize
        default: Value to return if deserialization fails
        
    Returns:
        Deserialized Python object or default value
    """
    try:
        return json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return default
