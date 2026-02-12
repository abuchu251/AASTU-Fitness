"""
Distributed tracing for request tracking across services.

Tracks requests using correlation IDs that propagate through all services.
"""
import uuid
import time
from typing import Optional, Dict, Any, List
from datetime import datetime
from contextvars import ContextVar
from loguru import logger

# Context variable for correlation ID (thread-safe)
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)


def get_correlation_id() -> Optional[str]:
    """Get current correlation ID from context."""
    return correlation_id_var.get()


def set_correlation_id(correlation_id: str):
    """Set correlation ID in context."""
    correlation_id_var.set(correlation_id)


def get_request_id() -> Optional[str]:
    """Get current request ID from context."""
    return request_id_var.get()


def set_request_id(request_id: str):
    """Set request ID in context."""
    request_id_var.set(request_id)


def generate_trace_id() -> str:
    """Generate a new trace ID."""
    return str(uuid.uuid4())


class TraceSpan:
    """Represents a span in distributed tracing."""
    def __init__(
        self,
        operation_name: str,
        service_name: str,
        correlation_id: Optional[str] = None,
        parent_span_id: Optional[str] = None
    ):
        self.span_id = str(uuid.uuid4())
        self.trace_id = correlation_id or generate_trace_id()
        self.operation_name = operation_name
        self.service_name = service_name
        self.parent_span_id = parent_span_id
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.duration: Optional[float] = None
        self.tags: Dict[str, Any] = {}
        self.logs: List[Dict[str, Any]] = []
        self.status: str = "started"
    
    def add_tag(self, key: str, value: Any):
        """Add tag to span."""
        self.tags[key] = value
    
    def add_log(self, message: str, level: str = "info", **kwargs):
        """Add log entry to span."""
        self.logs.append({
            "message": message,
            "level": level,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        })
    
    def finish(self, status: str = "success"):
        """Finish span."""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
        self.status = status
        logger.debug(
            f"Span {self.span_id} finished: {self.operation_name} "
            f"({self.service_name}) - {self.duration:.3f}s - {status}"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert span to dictionary."""
        return {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "operation_name": self.operation_name,
            "service_name": self.service_name,
            "parent_span_id": self.parent_span_id,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "status": self.status,
            "tags": self.tags,
            "logs": self.logs
        }


class TraceContext:
    """Context manager for distributed tracing."""
    def __init__(
        self,
        operation_name: str,
        service_name: str,
        correlation_id: Optional[str] = None
    ):
        self.span = TraceSpan(operation_name, service_name, correlation_id)
        self.correlation_id = correlation_id or self.span.trace_id
    
    def __enter__(self):
        set_correlation_id(self.correlation_id)
        set_request_id(self.span.span_id)
        logger.debug(f"Trace started: {self.span.operation_name} (correlation_id: {self.correlation_id})")
        return self.span
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        status = "error" if exc_type else "success"
        self.span.finish(status)
        
        if exc_type:
            self.span.add_log(f"Error: {exc_val}", level="error")
        
        return False  # Don't suppress exceptions


def trace_operation(operation_name: str, service_name: str):
    """
    Decorator for tracing operations.
    
    Usage:
        @trace_operation("get_user", "auth-service")
        async def get_user(user_id: str):
            ...
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            correlation_id = get_correlation_id() or generate_trace_id()
            with TraceContext(operation_name, service_name, correlation_id) as span:
                span.add_tag("function", func.__name__)
                span.add_tag("args_count", len(args))
                try:
                    result = await func(*args, **kwargs)
                    span.add_tag("success", True)
                    return result
                except Exception as e:
                    span.add_tag("success", False)
                    span.add_tag("error", str(e))
                    raise
        
        def sync_wrapper(*args, **kwargs):
            correlation_id = get_correlation_id() or generate_trace_id()
            with TraceContext(operation_name, service_name, correlation_id) as span:
                span.add_tag("function", func.__name__)
                span.add_tag("args_count", len(args))
                try:
                    result = func(*args, **kwargs)
                    span.add_tag("success", True)
                    return result
                except Exception as e:
                    span.add_tag("success", False)
                    span.add_tag("error", str(e))
                    raise
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def extract_trace_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """
    Extract trace headers from request headers.
    
    Args:
        headers: Request headers dictionary
        
    Returns:
        Dictionary with correlation_id and request_id
    """
    correlation_id = headers.get("X-Correlation-ID") or headers.get("x-correlation-id")
    request_id = headers.get("X-Request-ID") or headers.get("x-request-id")
    
    if correlation_id:
        set_correlation_id(correlation_id)
    if request_id:
        set_request_id(request_id)
    
    return {
        "correlation_id": correlation_id or generate_trace_id(),
        "request_id": request_id or generate_trace_id()
    }


def inject_trace_headers(headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """
    Inject trace headers into request headers.
    
    Args:
        headers: Existing headers dictionary (optional)
        
    Returns:
        Headers dictionary with trace headers added
    """
    if headers is None:
        headers = {}
    
    correlation_id = get_correlation_id() or generate_trace_id()
    request_id = get_request_id() or generate_trace_id()
    
    headers["X-Correlation-ID"] = correlation_id
    headers["X-Request-ID"] = request_id
    
    return headers

