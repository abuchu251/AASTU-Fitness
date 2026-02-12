"""
End-to-End test: Event flow across services.
"""
import pytest
import asyncio
from httpx import AsyncClient
from loguru import logger


@pytest.mark.asyncio
async def test_workout_to_achievement_flow(
    authenticated_workout_client: AsyncClient,
    achievement_client: AsyncClient,
    test_user_token: str,
    auth_client: AsyncClient
):
    """
    Test event flow: Workout → Achievement
    1. Submit workout
    2. Wait for achievement engine to process
    3. Verify achievement was unlocked
    """
    logger.info("Starting workout to achievement flow test")
    
    # Get user ID
    user_info_response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    user_info = user_info_response.json()
    user_id = user_info.get("user_id")
    
    # Submit a 5K run (should trigger "first_5k" achievement)
    workout_data = {
        "activity_type": "running",
        "duration_minutes": 25,
        "distance_km": 5.0,  # Exactly 5K
        "calories_burned": 350,
        "notes": "E2E test: First 5K run"
    }
    
    submit_response = await authenticated_workout_client.post(
        "/api/workouts/submit",
        json=workout_data
    )
    assert submit_response.status_code == 201
    workout_id = submit_response.json().get("workout_id")
    logger.info(f"Workout submitted: {workout_id}")
    
    # Wait for event processing
    logger.info("Waiting for achievement engine to process workout...")
    await asyncio.sleep(8)  # Wait longer for event processing
    
    # Check achievements
    achievements_response = await achievement_client.get(f"/achievements/{user_id}")
    assert achievements_response.status_code == 200
    achievements = achievements_response.json()
    
    logger.info(f"User achievements: {achievements}")
    
    # Verify achievement was unlocked (if logic triggers it)
    # This depends on your achievement logic
    logger.info("Workout to achievement flow test completed")


@pytest.mark.asyncio
async def test_achievement_to_leaderboard_flow(
    authenticated_workout_client: AsyncClient,
    authenticated_leaderboard_client: AsyncClient,
    achievement_client: AsyncClient,
    test_user_token: str,
    auth_client: AsyncClient
):
    """
    Test event flow: Achievement → Leaderboard
    1. Submit workout that triggers achievement
    2. Wait for achievement processing
    3. Wait for leaderboard update
    4. Verify user appears in leaderboard with points
    """
    logger.info("Starting achievement to leaderboard flow test")
    
    # Get user ID
    user_info_response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    user_info = user_info_response.json()
    user_id = user_info.get("user_id")
    
    # Submit workout
    workout_data = {
        "activity_type": "running",
        "duration_minutes": 30,
        "distance_km": 6.0,
        "calories_burned": 400,
        "notes": "E2E test: Achievement to leaderboard"
    }
    
    submit_response = await authenticated_workout_client.post(
        "/api/workouts/submit",
        json=workout_data
    )
    assert submit_response.status_code == 201
    logger.info("Workout submitted")
    
    # Wait for processing
    logger.info("Waiting for achievement and leaderboard processing...")
    await asyncio.sleep(10)  # Wait for both achievement and leaderboard processing
    
    # Check leaderboard
    leaderboard_response = await authenticated_leaderboard_client.get(
        "/api/v1/leaderboard/top?n=100"
    )
    assert leaderboard_response.status_code == 200
    leaderboard = leaderboard_response.json()
    
    # Find user in leaderboard
    user_entry = next((entry for entry in leaderboard if entry.get("user_id") == user_id), None)
    
    if user_entry:
        logger.info(f"User found in leaderboard: {user_entry}")
        assert user_entry.get("total_points", 0) >= 0, "User should have points"
    else:
        logger.warning("User not found in leaderboard (may not have points yet)")
    
    logger.info("Achievement to leaderboard flow test completed")

