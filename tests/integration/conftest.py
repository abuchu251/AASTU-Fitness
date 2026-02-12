"""
Pytest fixtures for integration tests.
"""
import pytest
import httpx
import os
from typing import AsyncGenerator


# Service URLs (can be overridden via environment variables)
AUTH_API_URL = os.getenv("E2E_AUTH_API_URL", "http://localhost:8012")
WORKOUT_API_URL = os.getenv("E2E_WORKOUT_API_URL", "http://localhost:8010")
ACHIEVEMENT_API_URL = os.getenv("E2E_ACHIEVEMENT_API_URL", "http://localhost:8011")
LEADERBOARD_API_URL = os.getenv("E2E_LEADERBOARD_API_URL", "http://localhost:8020")
NOTIFICATION_API_URL = os.getenv("E2E_NOTIFICATION_API_URL", "http://localhost:8030")


@pytest.fixture
async def auth_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client for auth service."""
    async with httpx.AsyncClient(base_url=AUTH_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture
async def workout_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client for workout service."""
    async with httpx.AsyncClient(base_url=WORKOUT_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture
async def achievement_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client for achievement service."""
    async with httpx.AsyncClient(base_url=ACHIEVEMENT_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture
async def leaderboard_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client for leaderboard service."""
    async with httpx.AsyncClient(base_url=LEADERBOARD_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture
async def notification_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client for notification service."""
    async with httpx.AsyncClient(base_url=NOTIFICATION_API_URL, timeout=30.0) as client:
        yield client

