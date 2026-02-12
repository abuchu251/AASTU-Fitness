"""
Graceful degradation implementation.

Allows services to continue operating with reduced functionality when
dependencies fail, rather than completely failing.
"""
from typing import Callable, Any, Optional, TypeVar, Coroutine
from functools import wraps
from loguru import logger
import asyncio

T = TypeVar('T')


class DegradationMode:
    """Degradation modes for graceful degradation."""
    FULL = "full"           # Full functionality
    DEGRADED = "degraded"   # Reduced functionality
    MINIMAL = "minimal"     # Minimal functionality
    FAILED = "failed"       # Complete failure


class GracefulDegradation:
    """
    Graceful degradation handler.
    
    Allows services to continue operating with reduced functionality
    when dependencies fail.
    """
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.mode = DegradationMode.FULL
        self.fallback_enabled = True
    
    def set_mode(self, mode: str):
        """Set degradation mode."""
        self.mode = mode
        logger.info(f"Service '{self.service_name}' degradation mode: {mode}")
    
    def is_degraded(self) -> bool:
        """Check if service is in degraded mode."""
        return self.mode in [DegradationMode.DEGRADED, DegradationMode.MINIMAL]
    
    def can_operate(self) -> bool:
        """Check if service can operate (even in degraded mode)."""
        return self.mode != DegradationMode.FAILED


def graceful_degradation(
    fallback_func: Optional[Callable] = None,
    degraded_response: Any = None,
    service_name: str = "unknown"
):
    """
    Decorator for graceful degradation.
    
    Args:
        fallback_func: Fallback function to call when primary fails
        degraded_response: Response to return in degraded mode
        service_name: Name of the service
        
    Usage:
        @graceful_degradation(
            fallback_func=fallback_handler,
            degraded_response={"status": "degraded", "data": []},
            service_name="workout-service"
        )
        async def get_workouts():
            ...
    """
    degradation = GracefulDegradation(service_name)
    
    def decorator(func: Callable) -> Callable:
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                try:
                    # Check if service is in degraded mode
                    if degradation.is_degraded():
                        logger.warning(
                            f"Service '{service_name}' operating in degraded mode. "
                            f"Using fallback response."
                        )
                        if fallback_func:
                            return await fallback_func(*args, **kwargs)
                        return degraded_response
                    
                    # Try primary function
                    try:
                        result = await func(*args, **kwargs)
                        # If successful and was degraded, restore full mode
                        if degradation.mode != DegradationMode.FULL:
                            degradation.set_mode(DegradationMode.FULL)
                        return result
                    except Exception as e:
                        logger.warning(
                            f"Primary function failed in '{service_name}': {e}. "
                            f"Attempting graceful degradation."
                        )
                        
                        # Set degraded mode
                        degradation.set_mode(DegradationMode.DEGRADED)
                        
                        # Try fallback
                        if fallback_func:
                            try:
                                return await fallback_func(*args, **kwargs)
                            except Exception as fallback_error:
                                logger.error(
                                    f"Fallback also failed in '{service_name}': {fallback_error}"
                                )
                                degradation.set_mode(DegradationMode.MINIMAL)
                                return degraded_response
                        
                        return degraded_response
                except Exception as e:
                    logger.error(f"Unexpected error in graceful degradation for '{service_name}': {e}")
                    degradation.set_mode(DegradationMode.FAILED)
                    if fallback_func:
                        try:
                            return await fallback_func(*args, **kwargs)
                        except:
                            return degraded_response
                    return degraded_response
            
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                try:
                    if degradation.is_degraded():
                        logger.warning(
                            f"Service '{service_name}' operating in degraded mode. "
                            f"Using fallback response."
                        )
                        if fallback_func:
                            return fallback_func(*args, **kwargs)
                        return degraded_response
                    
                    try:
                        result = func(*args, **kwargs)
                        if degradation.mode != DegradationMode.FULL:
                            degradation.set_mode(DegradationMode.FULL)
                        return result
                    except Exception as e:
                        logger.warning(
                            f"Primary function failed in '{service_name}': {e}. "
                            f"Attempting graceful degradation."
                        )
                        degradation.set_mode(DegradationMode.DEGRADED)
                        
                        if fallback_func:
                            try:
                                return fallback_func(*args, **kwargs)
                            except Exception as fallback_error:
                                logger.error(
                                    f"Fallback also failed in '{service_name}': {fallback_error}"
                                )
                                degradation.set_mode(DegradationMode.MINIMAL)
                                return degraded_response
                        
                        return degraded_response
                except Exception as e:
                    logger.error(f"Unexpected error in graceful degradation for '{service_name}': {e}")
                    degradation.set_mode(DegradationMode.FAILED)
                    if fallback_func:
                        try:
                            return fallback_func(*args, **kwargs)
                        except:
                            return degraded_response
                    return degraded_response
            
            return sync_wrapper
    
    return decorator


# Example fallback functions
async def fallback_empty_list(*args, **kwargs):
    """Fallback that returns empty list."""
    return []


async def fallback_empty_dict(*args, **kwargs):
    """Fallback that returns empty dict."""
    return {}


async def fallback_cached_data(cache_key: str, *args, **kwargs):
    """Fallback that returns cached data."""
    # In real implementation, would fetch from cache
    logger.info(f"Using cached data for key: {cache_key}")
    return {}

