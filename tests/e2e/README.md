# End-to-End (E2E) Tests

## Overview
End-to-end tests verify that the entire system works together, testing complete user journeys across all microservices.

## Prerequisites

1. **All services running**: Use `docker-compose up -d` to start all services
2. **Python dependencies**: Install test dependencies
   ```bash
   pip install pytest pytest-asyncio httpx loguru
   ```

## Running Tests

### Run all E2E tests
```bash
pytest tests/e2e/ -v
```

### Run specific test file
```bash
pytest tests/e2e/test_user_journey.py -v
```

### Run with output
```bash
pytest tests/e2e/ -v -s
```

## Test Scenarios

### 1. Complete User Journey
- User registration
- User login
- Workout submission
- Achievement unlocking
- Leaderboard viewing

### 2. Workout Submission Flow
- Submit workout
- Verify storage
- Verify event publishing

## Configuration

Set environment variables to point to your services:
```bash
export E2E_AUTH_API_URL=http://localhost:8012
export E2E_WORKOUT_API_URL=http://localhost:8010
export E2E_ACHIEVEMENT_API_URL=http://localhost:8011
export E2E_LEADERBOARD_API_URL=http://localhost:8020
export E2E_NOTIFICATION_API_URL=http://localhost:8030
```

## Test Data

Tests use a test user:
- Email: `e2e_test@example.com`
- Password: `TestPassword123!`
- Role: `employee`

## Notes

- Tests wait for event processing (5 seconds) to allow async operations
- Test users are created but not deleted (cleanup can be added)
- Tests assume services are healthy (health checks should pass)

