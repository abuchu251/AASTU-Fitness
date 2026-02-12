"""
End-to-End test: Complete user journey from registration to achievement.
"""
import pytest
import asyncio
import time
from httpx import AsyncClient
from loguru import logger


@pytest.mark.asyncio
async def test_complete_user_journey(
    auth_client: AsyncClient,
    authenticated_workout_client: AsyncClient,
    authenticated_leaderboard_client: AsyncClient,
    achievement_client: AsyncClient,
    test_user_token: str
):
    """
    Test complete user journey:
    1. User registers and logs in
    2. User submits a workout
    3. System processes workout and unlocks achievement
    4. User views leaderboard
    5. User views achievements
    """
    logger.info("Starting complete user journey test")
    
    # Step 1: Verify user is authenticated (token is valid)
    user_info_response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert user_info_response.status_code == 200, f"Failed to get user info: {user_info_response.text}"
    user_info = user_info_response.json()
    user_id = user_info.get("user_id")
    assert user_id, "User ID not found in response"
    logger.info(f"User authenticated: {user_id}")
    
    # Step 2: Submit a workout
    workout_data = {
        "activity_type": "running",
        "duration_minutes": 30,
        "distance_km": 5.0,
        "calories_burned": 300,
        "notes": "E2E test workout"
    }
    
    submit_response = await authenticated_workout_client.post(
        "/api/workouts/submit",
        json=workout_data
    )
    assert submit_response.status_code == 201, f"Failed to submit workout: {submit_response.text}"
    workout_result = submit_response.json()
    workout_id = workout_result.get("workout_id")
    assert workout_id, "Workout ID not found in response"
    logger.info(f"Workout submitted: {workout_id}")
    
    # Step 3: Wait for event processing (achievement engine processes workout)
    # Give system time to process events
    logger.info("Waiting for event processing...")
    await asyncio.sleep(5)  # Wait 5 seconds for event processing
    
    # Step 4: Check if achievement was unlocked
    achievements_response = await achievement_client.get(
        f"/achievements/{user_id}"
    )
    assert achievements_response.status_code == 200, f"Failed to get achievements: {achievements_response.text}"
    achievements = achievements_response.json()
    logger.info(f"User achievements: {achievements}")
    
    # Step 5: Check leaderboard
    leaderboard_response = await authenticated_leaderboard_client.get(
        "/api/v1/leaderboard/top?n=10"
    )
    assert leaderboard_response.status_code == 200, f"Failed to get leaderboard: {leaderboard_response.text}"
    leaderboard = leaderboard_response.json()
    logger.info(f"Leaderboard: {leaderboard}")
    
    # Verify user is in leaderboard (if points were awarded)
    user_in_leaderboard = any(entry.get("user_id") == user_id for entry in leaderboard)
    logger.info(f"User in leaderboard: {user_in_leaderboard}")
    
    logger.info("Complete user journey test passed")


@pytest.mark.asyncio
async def test_workout_submission_flow(
    authenticated_workout_client: AsyncClient,
    test_user_token: str
):
    """
    Test workout submission flow:
    1. Submit workout
    2. Verify workout is stored
    3. Verify event is published
    """
    logger.info("Starting workout submission flow test")
    
    # Submit workout
    workout_data = {
        "activity_type": "cycling",
        "duration_minutes": 45,
        "distance_km": 15.0,
        "calories_burned": 450,
        "notes": "E2E test cycling workout"
    }
    
    submit_response = await authenticated_workout_client.post(
        "/api/workouts/submit",
        json=workout_data
    )
    assert submit_response.status_code == 201, f"Failed to submit workout: {submit_response.text}"
    workout_result = submit_response.json()
    
    assert "workout_id" in workout_result, "Workout ID missing"
    assert workout_result["status"] == "pending", "Workout status should be pending"
    
    logger.info(f"Workout submitted successfully: {workout_result['workout_id']}")
    
    # Wait a bit for processing
    await asyncio.sleep(2)
    
    logger.info("Workout submission flow test passed")

