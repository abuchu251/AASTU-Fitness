"""
Rate limiting implementation for API endpoints.
"""
import time
from collections import defaultdict
from typing import Dict, Optional
from loguru import logger
from fastapi import HTTPException, status


class RateLimiter:
    """
    Simple in-memory rate limiter using token bucket algorithm.
    
    For production, consider using Redis-based rate limiting.
    """
    def __init__(
        self,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000,
        requests_per_day: int = 10000
    ):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.requests_per_day = requests_per_day
        
        # Track requests: {identifier: [(timestamp, count), ...]}
        self.minute_buckets: Dict[str, list] = defaultdict(list)
        self.hour_buckets: Dict[str, list] = defaultdict(list)
        self.day_buckets: Dict[str, list] = defaultdict(list)
    
    def _clean_old_entries(self, buckets: Dict[str, list], window_seconds: int):
        """Remove entries older than the time window."""
        current_time = time.time()
        for identifier in list(buckets.keys()):
            buckets[identifier] = [
                (ts, count) for ts, count in buckets[identifier]
                if current_time - ts < window_seconds
            ]
            if not buckets[identifier]:
                del buckets[identifier]
    
    def _get_count(self, buckets: Dict[str, list], window_seconds: int) -> int:
        """Get total count within time window."""
        current_time = time.time()
        return sum(
            count for ts, count in buckets.values()
            for bucket_list in [buckets]
            if current_time - ts < window_seconds
        )
    
    def is_allowed(
        self,
        identifier: str,
        requests_per_minute: Optional[int] = None,
        requests_per_hour: Optional[int] = None,
        requests_per_day: Optional[int] = None
    ) -> tuple:
        """
        Check if request is allowed.
        
        Args:
            identifier: Unique identifier (e.g., user_id, IP address)
            requests_per_minute: Override default per-minute limit
            requests_per_hour: Override default per-hour limit
            requests_per_day: Override default per-day limit
            
        Returns:
            Tuple of (is_allowed, error_message)
        """
        current_time = time.time()
        
        # Use provided limits or defaults
        rpm = requests_per_minute or self.requests_per_minute
        rph = requests_per_hour or self.requests_per_hour
        rpd = requests_per_day or self.requests_per_day
        
        # Clean old entries
        self._clean_old_entries(self.minute_buckets, 60)
        self._clean_old_entries(self.hour_buckets, 3600)
        self._clean_old_entries(self.day_buckets, 86400)
        
        # Check minute limit
        minute_count = sum(count for _, count in self.minute_buckets[identifier])
        if minute_count >= rpm:
            return False, f"Rate limit exceeded: {rpm} requests per minute"
        
        # Check hour limit
        hour_count = sum(count for _, count in self.hour_buckets[identifier])
        if hour_count >= rph:
            return False, f"Rate limit exceeded: {rph} requests per hour"
        
        # Check day limit
        day_count = sum(count for _, count in self.day_buckets[identifier])
        if day_count >= rpd:
            return False, f"Rate limit exceeded: {rpd} requests per day"
        
        # Record request
        self.minute_buckets[identifier].append((current_time, 1))
        self.hour_buckets[identifier].append((current_time, 1))
        self.day_buckets[identifier].append((current_time, 1))
        
        return True, None


# Global rate limiter instances
_rate_limiter: Optional[RateLimiter] = None


def get_rate_limiter(
    requests_per_minute: int = 60,
    requests_per_hour: int = 1000,
    requests_per_day: int = 10000
) -> RateLimiter:
    """Get or create global rate limiter instance."""
    global _rate_limiter
    
    if _rate_limiter is None:
        _rate_limiter = RateLimiter(
            requests_per_minute=requests_per_minute,
            requests_per_hour=requests_per_hour,
            requests_per_day=requests_per_day
        )
    
    return _rate_limiter


def rate_limit_middleware(
    requests_per_minute: int = 60,
    requests_per_hour: int = 1000,
    requests_per_day: int = 10000
):
    """
    FastAPI middleware factory for rate limiting.
    
    Usage:
        app.add_middleware(rate_limit_middleware(requests_per_minute=30))
    """
    from fastapi import Request
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import JSONResponse
    
    limiter = get_rate_limiter(requests_per_minute, requests_per_hour, requests_per_day)
    
    class RateLimitMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            # Get identifier (user_id from token or IP address)
            identifier = request.client.host  # Default to IP
            
            # Try to get user_id from token if available
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                try:
                    # Extract user_id from token (simplified - in production, decode JWT)
                    # For now, use IP + path as identifier
                    identifier = f"{request.client.host}:{request.url.path}"
                except Exception:
                    pass
            
            # Check rate limit
            is_allowed, error_message = limiter.is_allowed(
                identifier,
                requests_per_minute,
                requests_per_hour,
                requests_per_day
            )
            
            if not is_allowed:
                logger.warning(f"Rate limit exceeded for {identifier}: {error_message}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "detail": error_message,
                        "error": "rate_limit_exceeded"
                    },
                    headers={
                        "Retry-After": "60"  # Retry after 60 seconds
                    }
                )
            
            response = await call_next(request)
            
            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(requests_per_minute)
            response.headers["X-RateLimit-Remaining"] = str(
                requests_per_minute - sum(count for _, count in limiter.minute_buckets[identifier])
            )
            
            return response
    
    return RateLimitMiddleware

