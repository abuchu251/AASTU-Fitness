# Integration Tests

## Overview

Integration tests verify that multiple services work together correctly. Unlike E2E tests which test complete user journeys, integration tests focus on service-to-service interactions.

## Test Scenarios

### 1. Auth-to-Workout Integration
- Register user via auth service
- Login via auth service
- Use token to submit workout via workout service

### 2. Workout-to-Achievement Integration
- Submit workout
- Verify achievement service processes event
- Verify achievement is created

### 3. Achievement-to-Leaderboard Integration
- Achievement is unlocked
- Verify leaderboard service processes event
- Verify leaderboard is updated

### 4. Notification Integration
- Submit workout
- Verify notification service processes event
- Verify notification is created

## Running Tests

```bash
# Run all integration tests
pytest tests/integration/ -v

# Run specific test
pytest tests/integration/test_service_integration.py::test_auth_to_workout_integration -v
```

## Prerequisites

1. All services must be running:
   ```bash
   docker-compose up -d
   ```

2. Install test dependencies:
   ```bash
   pip install pytest pytest-asyncio httpx loguru
   ```

## Configuration

Set environment variables to point to your services:
```bash
export E2E_AUTH_API_URL=http://localhost:8012
export E2E_WORKOUT_API_URL=http://localhost:8010
export E2E_ACHIEVEMENT_API_URL=http://localhost:8011
export E2E_LEADERBOARD_API_URL=http://localhost:8020
export E2E_NOTIFICATION_API_URL=http://localhost:8030
```

## Differences from E2E Tests

- **E2E Tests**: Test complete user journeys end-to-end
- **Integration Tests**: Test service-to-service interactions
- **Unit Tests**: Test individual functions/classes in isolation

