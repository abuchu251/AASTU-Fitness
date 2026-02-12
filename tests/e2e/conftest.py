"""
Pytest configuration and fixtures for E2E tests.
"""
import pytest
import asyncio
import httpx
import os
from typing import AsyncGenerator, Generator
from loguru import logger

# API Base URLs
AUTH_API_URL = os.getenv("E2E_AUTH_API_URL", "http://localhost:8012")
WORKOUT_API_URL = os.getenv("E2E_WORKOUT_API_URL", "http://localhost:8010")
ACHIEVEMENT_API_URL = os.getenv("E2E_ACHIEVEMENT_API_URL", "http://localhost:8011")
LEADERBOARD_API_URL = os.getenv("E2E_LEADERBOARD_API_URL", "http://localhost:8020")
NOTIFICATION_API_URL = os.getenv("E2E_NOTIFICATION_API_URL", "http://localhost:8030")

# Test user credentials
TEST_USER_EMAIL = "e2e_test@example.com"
TEST_USER_PASSWORD = "TestPassword123!"
TEST_USER_NAME = "E2E Test User"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def auth_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create HTTP client for auth service."""
    async with httpx.AsyncClient(base_url=AUTH_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="session")
async def workout_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create HTTP client for workout service."""
    async with httpx.AsyncClient(base_url=WORKOUT_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="session")
async def achievement_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create HTTP client for achievement service."""
    async with httpx.AsyncClient(base_url=ACHIEVEMENT_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="session")
async def leaderboard_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create HTTP client for leaderboard service."""
    async with httpx.AsyncClient(base_url=LEADERBOARD_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="session")
async def notification_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """Create HTTP client for notification service."""
    async with httpx.AsyncClient(base_url=NOTIFICATION_API_URL, timeout=30.0) as client:
        yield client


@pytest.fixture(scope="function")
async def test_user_token(auth_client: httpx.AsyncClient) -> str:
    """
    Create a test user and return authentication token.
    Cleans up after test.
    """
    # Register user
    register_response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "name": TEST_USER_NAME,
            "role": "employee"
        }
    )
    
    if register_response.status_code == 201:
        logger.info(f"Created test user: {TEST_USER_EMAIL}")
    elif register_response.status_code == 400:
        # User might already exist, try to login
        logger.info(f"User {TEST_USER_EMAIL} already exists, attempting login")
    else:
        pytest.fail(f"Failed to register test user: {register_response.status_code} {register_response.text}")
    
    # Login to get token
    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        }
    )
    
    if login_response.status_code != 200:
        pytest.fail(f"Failed to login test user: {login_response.status_code} {login_response.text}")
    
    token_data = login_response.json()
    token = token_data.get("access_token")
    
    if not token:
        pytest.fail("No access token in login response")
    
    yield token
    
    # Cleanup: Delete user (if API supports it)
    # Note: This is optional and depends on your API design
    # For now, we'll leave test users in the database


@pytest.fixture(scope="function")
async def authenticated_workout_client(
    workout_client: httpx.AsyncClient,
    test_user_token: str
) -> httpx.AsyncClient:
    """Create authenticated workout client."""
    workout_client.headers["Authorization"] = f"Bearer {test_user_token}"
    return workout_client


@pytest.fixture(scope="function")
async def authenticated_leaderboard_client(
    leaderboard_client: httpx.AsyncClient,
    test_user_token: str
) -> httpx.AsyncClient:
    """Create authenticated leaderboard client."""
    leaderboard_client.headers["Authorization"] = f"Bearer {test_user_token}"
    return leaderboard_client


def pytest_configure(config):
    """Configure pytest."""
    logger.info("E2E Test Suite Starting")
    logger.info(f"Auth API: {AUTH_API_URL}")
    logger.info(f"Workout API: {WORKOUT_API_URL}")
    logger.info(f"Achievement API: {ACHIEVEMENT_API_URL}")
    logger.info(f"Leaderboard API: {LEADERBOARD_API_URL}")
    logger.info(f"Notification API: {NOTIFICATION_API_URL}")

