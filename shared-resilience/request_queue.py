"""
Request queuing for resilient service communication.

Queues requests when services are down and processes them when services recover.
"""
import asyncio
import uuid
from typing import Dict, Any, Optional, Callable, Coroutine
from datetime import datetime
from collections import deque
from loguru import logger

from .http_client import check_service_health, resilient_http_request
from .metrics import get_metrics_collector


class RequestQueue:
    """
    Queue for storing requests when service is unavailable.
    
    Requests are queued when service is down and processed when service recovers.
    """
    def __init__(
        self,
        service_url: str,
        max_size: int = 1000,
        retry_interval: int = 5,
        max_retries: int = 3
    ):
        self.service_url = service_url
        self.max_size = max_size
        self.retry_interval = retry_interval
        self.max_retries = max_retries
        
        self.queue: deque = deque(maxlen=max_size)
        self.processing = False
        self._task: Optional[asyncio.Task] = None
    
    async def enqueue(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Enqueue a request to be processed later.
        
        Args:
            method: HTTP method
            url: Request URL
            **kwargs: Request arguments
            
        Returns:
            Dict with status and request_id
        """
        if len(self.queue) >= self.max_size:
            logger.warning(f"Request queue for {self.service_url} is full, dropping request")
            return {
                "status": "dropped",
                "message": "Queue is full"
            }
        
        request_id = str(uuid.uuid4())
        request = {
            "id": request_id,
            "method": method,
            "url": url,
            "kwargs": kwargs,
            "timestamp": datetime.now(),
            "retries": 0
        }
        
        self.queue.append(request)
        logger.info(f"Request {request_id} queued for {self.service_url} (queue size: {len(self.queue)})")
        
        # Record metrics
        metrics = get_metrics_collector()
        metrics.record_queue_enqueue()
        
        # Start processing if not already running
        if not self.processing:
            self._task = asyncio.create_task(self._process_queue())
        
        return {
            "status": "queued",
            "request_id": request_id,
            "queue_size": len(self.queue)
        }
    
    async def _process_queue(self):
        """Process queued requests when service is available."""
        self.processing = True
        logger.info(f"Starting queue processor for {self.service_url}")
        
        while self.queue:
            # Check if service is healthy
            if not await check_service_health(self.service_url):
                logger.debug(f"Service {self.service_url} still unhealthy, waiting {self.retry_interval}s")
                await asyncio.sleep(self.retry_interval)
                continue
            
            # Process requests
            processed = []
            while self.queue:
                request = self.queue[0]
                
                try:
                    # Make request
                    response = await resilient_http_request(
                        request["method"],
                        request["url"],
                        check_health=False,  # Already checked
                        **request["kwargs"]
                    )
                    
                    logger.info(
                        f"Processed queued request {request['id']} for {self.service_url} "
                        f"(status: {response.status_code})"
                    )
                    
                    # Record metrics
                    metrics = get_metrics_collector()
                    metrics.record_queue_process(success=True)
                    
                    # Remove from queue
                    self.queue.popleft()
                    processed.append(request["id"])
                    
                except Exception as e:
                    request["retries"] += 1
                    
                    if request["retries"] >= self.max_retries:
                        logger.error(
                            f"Request {request['id']} failed after {self.max_retries} retries, removing from queue"
                        )
                        # Record metrics
                        metrics = get_metrics_collector()
                        metrics.record_queue_process(success=False)
                        self.queue.popleft()
                    else:
                        logger.warning(
                            f"Request {request['id']} failed (retry {request['retries']}/{self.max_retries}): {e}"
                        )
                        # Move to end of queue for retry
                        self.queue.rotate(-1)
                        break
            
            if processed:
                logger.info(f"Processed {len(processed)} queued requests for {self.service_url}")
            
            # Small delay between batches
            await asyncio.sleep(1)
        
        self.processing = False
        logger.info(f"Queue processor for {self.service_url} finished")
    
    def get_queue_size(self) -> int:
        """Get current queue size."""
        return len(self.queue)
    
    def clear_queue(self):
        """Clear all queued requests."""
        self.queue.clear()
        logger.info(f"Queue cleared for {self.service_url}")


# Global request queues
_request_queues: Dict[str, RequestQueue] = {}


def get_request_queue(service_url: str, **kwargs) -> RequestQueue:
    """
    Get or create request queue for a service.
    
    Args:
        service_url: Base URL of the service
        **kwargs: RequestQueue initialization arguments
        
    Returns:
        RequestQueue instance
    """
    if service_url not in _request_queues:
        _request_queues[service_url] = RequestQueue(service_url, **kwargs)
        logger.info(f"Created request queue for {service_url}")
    
    return _request_queues[service_url]


async def queued_request(
    service_url: str,
    method: str,
    url: str,
    check_health: bool = True,
    **kwargs
) -> Any:
    """
    Make request with automatic queuing if service is down.
    
    Args:
        service_url: Base URL of the service
        method: HTTP method
        url: Request URL
        check_health: Whether to check health before request
        **kwargs: Request arguments
        
    Returns:
        Response if service is up, or queued request info if service is down
    """
    # Check health
    if check_health and not await check_service_health(service_url):
        logger.warning(f"Service {service_url} is down, queuing request")
        queue = get_request_queue(service_url)
        return await queue.enqueue(method, url, **kwargs)
    
    # Service is up, make request directly
    try:
        return await resilient_http_request(method, url, check_health=False, **kwargs)
    except Exception as e:
        logger.warning(f"Request failed for {service_url}, queuing for retry: {e}")
        queue = get_request_queue(service_url)
        return await queue.enqueue(method, url, **kwargs)

