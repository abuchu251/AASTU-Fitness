"""
Resilient HTTP client for service-to-service communication.

Provides HTTP client with:
- Circuit breaker protection
- Retry logic with exponential backoff
- Timeout configuration
- Connection pooling
- Health check integration
- Request deduplication
- Distributed tracing
"""
import os
import httpx
import asyncio
import hashlib
import uuid
from typing import Optional, Dict, Any, Callable
from functools import lru_cache
from datetime import datetime, timedelta
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .circuit_breaker import get_http_circuit_breaker, CircuitBreakerError
from .graceful_degradation import graceful_degradation, fallback_empty_dict

# Configuration
HTTP_TIMEOUT = int(os.getenv("HTTP_TIMEOUT", "10"))  # Default 10 seconds
HTTP_RETRY_ATTEMPTS = int(os.getenv("HTTP_RETRY_ATTEMPTS", "3"))
HTTP_RETRY_MIN_WAIT = float(os.getenv("HTTP_RETRY_MIN_WAIT", "1.0"))
HTTP_RETRY_MAX_WAIT = float(os.getenv("HTTP_RETRY_MAX_WAIT", "10.0"))
HTTP_MAX_CONNECTIONS = int(os.getenv("HTTP_MAX_CONNECTIONS", "100"))
HTTP_MAX_KEEPALIVE = int(os.getenv("HTTP_MAX_KEEPALIVE", "20"))

# Timeout hierarchies
TIMEOUT_HIERARCHIES = {
    "critical": int(os.getenv("HTTP_TIMEOUT_CRITICAL", "5")),
    "normal": int(os.getenv("HTTP_TIMEOUT_NORMAL", "10")),
    "background": int(os.getenv("HTTP_TIMEOUT_BACKGROUND", "30"))
}

# Global HTTP client with connection pooling
_http_client: Optional[httpx.AsyncClient] = None

# Request deduplication cache
_request_cache: Dict[str, tuple] = {}  # {hash: (result, timestamp)}
_cache_ttl = 60  # Cache for 60 seconds


def get_http_client() -> httpx.AsyncClient:
    """Get or create global HTTP client with connection pooling."""
    global _http_client
    
    if _http_client is None:
        _http_client = httpx.AsyncClient(
            limits=httpx.Limits(
                max_keepalive_connections=HTTP_MAX_KEEPALIVE,
                max_connections=HTTP_MAX_CONNECTIONS
            ),
            timeout=httpx.Timeout(HTTP_TIMEOUT),
            follow_redirects=True
        )
        logger.info(f"HTTP client created (max_connections={HTTP_MAX_CONNECTIONS}, max_keepalive={HTTP_MAX_KEEPALIVE})")
    
    return _http_client


async def check_service_health(service_url: str, timeout: float = 2.0) -> bool:
    """
    Check if a service is healthy before making requests.
    
    Args:
        service_url: Base URL of the service
        timeout: Health check timeout in seconds
        
    Returns:
        True if service is healthy, False otherwise
    """
    metrics = get_metrics_collector()
    
    try:
        client = get_http_client()
        response = await asyncio.wait_for(
            client.get(f"{service_url}/health", timeout=timeout),
            timeout=timeout
        )
        is_healthy = response.status_code == 200
        metrics.record_health_check(is_healthy)
        logger.debug(f"Health check for {service_url}: {'healthy' if is_healthy else 'unhealthy'}")
        return is_healthy
    except Exception as e:
        metrics.record_health_check(False)
        logger.warning(f"Health check failed for {service_url}: {e}")
        return False


def get_request_hash(method: str, url: str, data: Optional[Dict] = None, params: Optional[Dict] = None) -> str:
    """
    Generate hash for request deduplication.
    
    Args:
        method: HTTP method
        url: Request URL
        data: Request body data
        params: Query parameters
        
    Returns:
        MD5 hash of the request
    """
    request_str = f"{method.upper()}{url}"
    if data:
        import json
        request_str += json.dumps(data, sort_keys=True)
    if params:
        import json
        request_str += json.dumps(params, sort_keys=True)
    
    return hashlib.md5(request_str.encode()).hexdigest()


async def resilient_http_request(
    method: str,
    url: str,
    timeout: Optional[int] = None,
    timeout_level: str = "normal",
    check_health: bool = True,
    enable_deduplication: bool = False,
    enable_tracing: bool = True,
    **kwargs
) -> httpx.Response:
    """
    Make resilient HTTP request with all resilience patterns.
    
    Args:
        method: HTTP method (GET, POST, etc.)
        url: Request URL
        timeout: Custom timeout in seconds (overrides timeout_level)
        timeout_level: Timeout hierarchy level (critical, normal, background)
        check_health: Whether to check service health before request
        enable_deduplication: Whether to deduplicate identical requests
        enable_tracing: Whether to add correlation ID for tracing
        **kwargs: Additional httpx request arguments
        
    Returns:
        httpx.Response object
        
    Raises:
        httpx.HTTPError: If request fails after retries
        CircuitBreakerError: If circuit breaker is open
    """
    # Determine timeout
    if timeout is None:
        timeout = TIMEOUT_HIERARCHIES.get(timeout_level, TIMEOUT_HIERARCHIES["normal"])
    
    # Check health if enabled
    if check_health:
        base_url = url.split('/api')[0] if '/api' in url else url.rsplit('/', 1)[0]
        if not await check_service_health(base_url):
            logger.warning(f"Service {base_url} is unhealthy, but proceeding with request")
    
    # Request deduplication
    if enable_deduplication:
        req_hash = get_request_hash(method, url, kwargs.get('json'), kwargs.get('params'))
        if req_hash in _request_cache:
            result, timestamp = _request_cache[req_hash]
            if (datetime.now() - timestamp).total_seconds() < _cache_ttl:
                logger.debug(f"Returning cached result for {method} {url}")
                return result
    
    # Add correlation ID for distributed tracing
    if enable_tracing:
        kwargs['headers'] = inject_trace_headers(kwargs.get('headers'))
        correlation_id = get_correlation_id()
        logger.debug(f"Request {method} {url} with correlation ID: {correlation_id}")
    
    # Get circuit breaker
    breaker = get_http_circuit_breaker()
    
    # Get metrics collector
    metrics = get_metrics_collector()
    
    # Retry decorator
    @retry(
        stop=stop_after_attempt(HTTP_RETRY_ATTEMPTS),
        wait=wait_exponential(multiplier=1, min=HTTP_RETRY_MIN_WAIT, max=HTTP_RETRY_MAX_WAIT),
        retry=retry_if_exception_type((httpx.NetworkError, httpx.TimeoutException)),
        reraise=True
    )
    async def _make_request():
        """Internal function to make HTTP request with circuit breaker."""
        client = get_http_client()
        
        # Update timeout
        client.timeout = httpx.Timeout(timeout)
        
        # Track request start time
        start_time = time.time()
        
        try:
            # Make request through circuit breaker
            if hasattr(breaker, 'call_async'):
                response = await breaker.call_async(
                    lambda: client.request(method, url, **kwargs)
                )
            else:
                response = await client.request(method, url, **kwargs)
            
            # Calculate response time
            response_time = time.time() - start_time
            
            # Record metrics
            metrics.record_request(
                success=response.status_code < 400,
                response_time=response_time
            )
            
            # Cache result if deduplication enabled
            if enable_deduplication:
                req_hash = get_request_hash(method, url, kwargs.get('json'), kwargs.get('params'))
                _request_cache[req_hash] = (response, datetime.now())
                # Clean old cache entries
                _clean_cache()
            
            return response
        
        except asyncio.TimeoutError:
            metrics.record_timeout(f"{method} {url}")
            metrics.record_request(success=False, error_type="timeout")
            raise
        except Exception as e:
            response_time = time.time() - start_time
            error_type = type(e).__name__
            metrics.record_request(success=False, response_time=response_time, error_type=error_type)
            raise
    
    try:
        return await _make_request()
    except CircuitBreakerError as e:
        metrics.record_circuit_breaker_failure("http")
        logger.error(f"Circuit breaker is open for {url}: {e}")
        raise
    except Exception as e:
        # Record retry if this is a retry attempt
        if HTTP_RETRY_ATTEMPTS > 1:
            metrics.record_retry(success=False)
        logger.error(f"HTTP request failed for {method} {url}: {e}")
        raise


def _clean_cache():
    """Clean old entries from request cache."""
    current_time = datetime.now()
    expired_keys = [
        key for key, (_, timestamp) in _request_cache.items()
        if (current_time - timestamp).total_seconds() > _cache_ttl
    ]
    for key in expired_keys:
        del _request_cache[key]


# Convenience functions
async def resilient_get(url: str, **kwargs) -> httpx.Response:
    """Make resilient GET request."""
    return await resilient_http_request("GET", url, **kwargs)


async def resilient_post(url: str, **kwargs) -> httpx.Response:
    """Make resilient POST request."""
    return await resilient_http_request("POST", url, **kwargs)


async def resilient_put(url: str, **kwargs) -> httpx.Response:
    """Make resilient PUT request."""
    return await resilient_http_request("PUT", url, **kwargs)


async def resilient_delete(url: str, **kwargs) -> httpx.Response:
    """Make resilient DELETE request."""
    return await resilient_http_request("DELETE", url, **kwargs)


async def shutdown_http_client():
    """Shutdown HTTP client and cleanup."""
    global _http_client
    if _http_client:
        await _http_client.aclose()
        _http_client = None
        logger.info("HTTP client shut down")

