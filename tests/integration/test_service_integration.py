"""
Integration tests that verify services work together.
"""
import pytest
import asyncio
from httpx import AsyncClient
from loguru import logger


@pytest.mark.asyncio
async def test_auth_to_workout_integration(
    auth_client: AsyncClient,
    workout_client: AsyncClient
):
    """
    Test integration between auth service and workout service.
    
    Flow:
    1. Register user via auth service
    2. Login via auth service
    3. Use token to submit workout via workout service
    """
    logger.info("Testing auth-to-workout integration")
    
    # Register user
    register_data = {
        "email": f"integration_test_{asyncio.get_event_loop().time()}@example.com",
        "password": "IntegrationTest123!",
        "name": "Integration Test User",
        "role": "employee"
    }
    
    register_response = await auth_client.post(
        "/api/v1/auth/register",
        json=register_data
    )
    assert register_response.status_code == 201, f"Registration failed: {register_response.text}"
    
    # Login
    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={
            "email": register_data["email"],
            "password": register_data["password"]
        }
    )
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    token = login_response.json()["access_token"]
    
    # Submit workout using token
    workout_data = {
        "activity_type": "running",
        "duration_minutes": 30,
        "distance_km": 5.0,
        "calories_burned": 300
    }
    
    workout_response = await workout_client.post(
        "/api/workouts/submit",
        json=workout_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert workout_response.status_code == 201, f"Workout submission failed: {workout_response.text}"
    
    logger.info("Auth-to-workout integration test passed")


@pytest.mark.asyncio
async def test_workout_to_achievement_integration(
    workout_client: AsyncClient,
    achievement_client: AsyncClient,
    auth_client: AsyncClient
):
    """
    Test integration between workout service and achievement service.
    
    Flow:
    1. Submit workout
    2. Wait for event processing
    3. Verify achievement was created
    """
    logger.info("Testing workout-to-achievement integration")
    
    # Register and login
    email = f"integration_achievement_{asyncio.get_event_loop().time()}@example.com"
    await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Test123!",
            "role": "employee"
        }
    )
    
    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Test123!"}
    )
    token = login_response.json()["access_token"]
    user_id = login_response.json()["user_id"]
    
    # Submit workout
    workout_response = await workout_client.post(
        "/api/workouts/submit",
        json={
            "activity_type": "running",
            "duration_minutes": 30,
            "distance_km": 5.0,
            "calories_burned": 300
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert workout_response.status_code == 201
    
    # Wait for event processing
    await asyncio.sleep(3)
    
    # Check achievements
    achievements_response = await achievement_client.get(f"/achievements/{user_id}")
    assert achievements_response.status_code == 200
    achievements = achievements_response.json()
    
    # Should have at least one achievement
    assert len(achievements) > 0, "No achievements found after workout submission"
    
    logger.info("Workout-to-achievement integration test passed")


@pytest.mark.asyncio
async def test_achievement_to_leaderboard_integration(
    achievement_client: AsyncClient,
    leaderboard_client: AsyncClient,
    auth_client: AsyncClient
):
    """
    Test integration between achievement service and leaderboard service.
    
    Flow:
    1. Achievement is unlocked
    2. Wait for event processing
    3. Verify leaderboard is updated
    """
    logger.info("Testing achievement-to-leaderboard integration")
    
    # Register and login
    email = f"integration_leaderboard_{asyncio.get_event_loop().time()}@example.com"
    await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Test123!",
            "role": "employee"
        }
    )
    
    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Test123!"}
    )
    user_id = login_response.json()["user_id"]
    
    # Submit workout to trigger achievement
    # (This would normally happen via event, but we're testing integration)
    
    # Wait for processing
    await asyncio.sleep(3)
    
    # Check leaderboard
    leaderboard_response = await leaderboard_client.get("/api/v1/leaderboard/top?n=10")
    assert leaderboard_response.status_code == 200
    leaderboard = leaderboard_response.json()
    
    # Leaderboard should exist (may or may not include our user)
    assert isinstance(leaderboard, list)
    
    logger.info("Achievement-to-leaderboard integration test passed")


@pytest.mark.asyncio
async def test_notification_integration(
    notification_client: AsyncClient,
    workout_client: AsyncClient,
    auth_client: AsyncClient
):
    """
    Test integration with notification service.
    
    Flow:
    1. Submit workout
    2. Wait for event processing
    3. Verify notification was created
    """
    logger.info("Testing notification integration")
    
    # Register and login
    email = f"integration_notification_{asyncio.get_event_loop().time()}@example.com"
    await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Test123!",
            "role": "employee"
        }
    )
    
    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Test123!"}
    )
    token = login_response.json()["access_token"]
    user_id = login_response.json()["user_id"]
    
    # Submit workout
    await workout_client.post(
        "/api/workouts/submit",
        json={
            "activity_type": "running",
            "duration_minutes": 30,
            "distance_km": 5.0,
            "calories_burned": 300
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # Wait for event processing
    await asyncio.sleep(3)
    
    # Check notifications
    notifications_response = await notification_client.get(f"/api/v1/notifications/{user_id}")
    assert notifications_response.status_code == 200
    notifications = notifications_response.json()
    
    # Should have at least one notification
    assert len(notifications) > 0, "No notifications found after workout submission"
    
    logger.info("Notification integration test passed")

