import pytest
from unittest.mock import AsyncMock, MagicMock
from app.logic import evaluate_for_achievements


@pytest.mark.asyncio
async def test_evaluate_for_achievements_returns_achievement():
    """
    Test that evaluate_for_achievements returns a list with at least one achievement
    for a qualifying workout.
    """
    # Construct sample workout
    workout = {
        "workoutId": "W1",
        "userId": "U1",
        "type": "running",
        "distance": 5.2,
        "duration": 30
    }
    
    # Mock session with fake achievements table query that returns no prior achievements
    mock_session = AsyncMock()
    mock_result = AsyncMock()
    # scalar_one_or_none returns None, meaning no achievement exists
    mock_result.scalar_one_or_none.return_value = None
    mock_session.execute.return_value = mock_result
    
    # Call evaluate_for_achievements
    achievements = await evaluate_for_achievements(mock_session, workout)
    
    # Assert it returns a list with at least one achievement dict
    assert isinstance(achievements, list)
    assert len(achievements) >= 1
    assert isinstance(achievements[0], dict)
    
    # Verify the achievement has expected fields
    achievement = achievements[0]
    assert "achievementId" in achievement
    assert achievement["userId"] == "U1"
    assert achievement["type"] == "first_5k"
    assert achievement["level"] == "silver"
    assert achievement["points"] == 50
    assert achievement["reason"] == "Completed first 5km run"
