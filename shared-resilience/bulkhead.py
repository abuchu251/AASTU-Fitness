"""
Bulkhead pattern implementation for resource isolation.

The bulkhead pattern isolates resources (threads, connections, etc.) into pools
so that if one resource pool fails, it doesn't affect others.
"""
import asyncio
import os
from typing import Callable, Any, Optional, TypeVar, Coroutine
from functools import wraps
from loguru import logger
from concurrent.futures import ThreadPoolExecutor
import threading

T = TypeVar('T')

# Configuration
BULKHEAD_MAX_WORKERS = int(os.getenv("BULKHEAD_MAX_WORKERS", "10"))
BULKHEAD_MAX_SIZE = int(os.getenv("BULKHEAD_MAX_SIZE", "20"))


class BulkheadPool:
    """
    Bulkhead pool for isolating resources.
    
    Each pool has a limited number of workers/connections to prevent
    resource exhaustion in one area from affecting others.
    """
    def __init__(
        self,
        name: str,
        max_workers: int = BULKHEAD_MAX_WORKERS,
        max_size: int = BULKHEAD_MAX_SIZE
    ):
        self.name = name
        self.max_workers = max_workers
        self.max_size = max_size
        self.semaphore = asyncio.Semaphore(max_size)
        self.executor: Optional[ThreadPoolExecutor] = None
        self._lock = threading.Lock()
        self.active_tasks = 0
        self.total_tasks = 0
        self.rejected_tasks = 0
    
    def _get_executor(self) -> ThreadPoolExecutor:
        """Get or create thread pool executor."""
        with self._lock:
            if self.executor is None:
                self.executor = ThreadPoolExecutor(
                    max_workers=self.max_workers,
                    thread_name_prefix=f"bulkhead-{self.name}"
                )
                logger.info(f"Bulkhead '{self.name}' executor created with {self.max_workers} workers")
            return self.executor
    
    async def execute_async(
        self,
        func: Callable[..., Coroutine[Any, Any, T]],
        *args,
        **kwargs
    ) -> T:
        """
        Execute async function within bulkhead pool.
        
        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            RuntimeError: If bulkhead is full
        """
        # Check if we can acquire semaphore
        if not self.semaphore.locked():
            try:
                await asyncio.wait_for(
                    self.semaphore.acquire(),
                    timeout=1.0  # Wait max 1 second
                )
            except asyncio.TimeoutError:
                self.rejected_tasks += 1
                raise RuntimeError(
                    f"Bulkhead '{self.name}' is full. "
                    f"Active tasks: {self.active_tasks}/{self.max_size}. "
                    f"Please retry later."
                )
        else:
            # Try to acquire without waiting
            if not self.semaphore.locked():
                await self.semaphore.acquire()
            else:
                self.rejected_tasks += 1
                raise RuntimeError(
                    f"Bulkhead '{self.name}' is full. "
                    f"Active tasks: {self.active_tasks}/{self.max_size}"
                )
        
        self.active_tasks += 1
        self.total_tasks += 1
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            self.active_tasks -= 1
            self.semaphore.release()
            logger.debug(
                f"Bulkhead '{self.name}' task completed. "
                f"Active: {self.active_tasks}/{self.max_size}"
            )
    
    def execute_sync(
        self,
        func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        Execute sync function within bulkhead pool.
        
        Args:
            func: Sync function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            RuntimeError: If bulkhead is full
        """
        executor = self._get_executor()
        
        # Check if executor has capacity
        if executor._threads and len(executor._threads) >= self.max_workers:
            self.rejected_tasks += 1
            raise RuntimeError(
                f"Bulkhead '{self.name}' executor is full. "
                f"Max workers: {self.max_workers}"
            )
        
        self.total_tasks += 1
        
        try:
            future = executor.submit(func, *args, **kwargs)
            result = future.result()  # Wait for result
            return result
        except Exception as e:
            logger.error(f"Bulkhead '{self.name}' task failed: {e}")
            raise
        finally:
            logger.debug(f"Bulkhead '{self.name}' sync task completed")
    
    def get_stats(self) -> dict:
        """Get bulkhead statistics."""
        return {
            "name": self.name,
            "max_workers": self.max_workers,
            "max_size": self.max_size,
            "active_tasks": self.active_tasks,
            "total_tasks": self.total_tasks,
            "rejected_tasks": self.rejected_tasks,
            "available_slots": self.max_size - self.active_tasks
        }
    
    def shutdown(self):
        """Shutdown bulkhead pool."""
        if self.executor:
            self.executor.shutdown(wait=True)
            logger.info(f"Bulkhead '{self.name}' executor shut down")


# Global bulkhead pools
_bulkhead_pools: dict[str, BulkheadPool] = {}


def get_bulkhead_pool(
    name: str,
    max_workers: int = BULKHEAD_MAX_WORKERS,
    max_size: int = BULKHEAD_MAX_SIZE
) -> BulkheadPool:
    """
    Get or create a bulkhead pool.
    
    Args:
        name: Pool name (e.g., 'database', 'rabbitmq', 'http')
        max_workers: Maximum number of worker threads
        max_size: Maximum number of concurrent tasks
        
    Returns:
        BulkheadPool instance
    """
    global _bulkhead_pools
    
    if name not in _bulkhead_pools:
        _bulkhead_pools[name] = BulkheadPool(name, max_workers, max_size)
        logger.info(f"Created bulkhead pool '{name}' (workers: {max_workers}, size: {max_size})")
    
    return _bulkhead_pools[name]


def bulkhead(
    pool_name: str,
    max_workers: int = BULKHEAD_MAX_WORKERS,
    max_size: int = BULKHEAD_MAX_SIZE
):
    """
    Decorator to execute function within bulkhead pool.
    
    Usage:
        @bulkhead('database', max_workers=5, max_size=10)
        async def database_operation():
            ...
    """
    def decorator(func: Callable) -> Callable:
        pool = get_bulkhead_pool(pool_name, max_workers, max_size)
        
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                return await pool.execute_async(func, *args, **kwargs)
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                return pool.execute_sync(func, *args, **kwargs)
            return sync_wrapper
    
    return decorator

