# API Documentation

## Overview

The Event-Driven Fitness Platform exposes REST APIs through 5 microservices. All services use FastAPI and provide interactive Swagger documentation at `/docs` endpoints.

---

## Base URLs

| Service | Local | Docker | Kubernetes |
|---------|-------|--------|------------|
| Auth Service | http://localhost:8012 | http://auth-service:8012 | http://auth-service.fitness-platform.svc.cluster.local:8012 |
| Workout Service | http://localhost:8010 | http://workout-ingest-service:8010 | http://workout-ingest-service.fitness-platform.svc.cluster.local:8010 |
| Achievement Service | http://localhost:8011 | http://achievement-engine:8011 | http://achievement-engine.fitness-platform.svc.cluster.local:8011 |
| Leaderboard Service | http://localhost:8020 | http://analytics-leaderboard-service:8020 | http://analytics-leaderboard-service.fitness-platform.svc.cluster.local:8020 |
| Notification Service | http://localhost:8030 | http://notification-service:8030 | http://notification-service.fitness-platform.svc.cluster.local:8030 |

---

## Authentication

All protected endpoints require JWT authentication via Bearer token.

### Getting a Token

```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "role": "employee",
  "email": "user@example.com"
}
```

### Using the Token

Include token in Authorization header:

```bash
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## Auth Service API

**Base Path**: `/api/v1/auth`

### Register User
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123",
  "name": "John Doe",
  "role": "employee",
  "department": "Engineering"
}
```

**Response**: `201 Created`
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "employee",
  "department": "Engineering",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response**: `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "role": "employee",
  "email": "user@example.com"
}
```

### Get Current User
```http
GET /api/v1/auth/me
Authorization: Bearer <token>
```

**Response**: `200 OK`
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "employee",
  "department": "Engineering",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Update Profile
```http
PUT /api/v1/auth/me
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Jane Doe",
  "department": "Marketing"
}
```

---

## Workout Service API

**Base Path**: `/api`

### Submit Workout
```http
POST /api/workouts/submit
Authorization: Bearer <token>
Content-Type: application/json

{
  "activity_type": "running",
  "duration_minutes": 30,
  "distance_km": 5.0,
  "calories_burned": 300,
  "notes": "Morning run"
}
```

**Response**: `201 Created`
```json
{
  "workout_id": "workout-123",
  "status": "pending",
  "message": "Workout submitted successfully"
}
```

### Get Workouts
```http
GET /api/workouts?user_id=<user_id>&status=completed&limit=50
Authorization: Bearer <token>
```

**Response**: `200 OK`
```json
[
  {
    "workout_id": "workout-123",
    "user_id": "user-456",
    "activity_type": "running",
    "duration_minutes": 30,
    "distance_km": 5.0,
    "calories_burned": 300,
    "status": "approved",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

### Approve Workout (HR Admin)
```http
POST /api/workouts/{workout_id}/approve
Authorization: Bearer <token>
```

### Reject Workout (HR Admin)
```http
POST /api/workouts/{workout_id}/reject
Authorization: Bearer <token>
Content-Type: application/json

{
  "reason": "Invalid data"
}
```

---

## Achievement Service API

**Base Path**: `/`

### Get User Achievements
```http
GET /achievements/{user_id}
```

**Response**: `200 OK`
```json
[
  {
    "achievement_id": "ach-123",
    "user_id": "user-456",
    "type": "first_5k",
    "level": "bronze",
    "points": 10,
    "reason": "Completed first 5K run",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

---

## Leaderboard Service API

**Base Path**: `/api/v1`

### Get Top Users
```http
GET /api/v1/leaderboard/top?n=10&event_id=<optional>
```

**Response**: `200 OK`
```json
[
  {
    "user_id": "user-123",
    "total_points": 500,
    "rank": 1
  },
  {
    "user_id": "user-456",
    "total_points": 300,
    "rank": 2
  }
]
```

---

## Notification Service API

**Base Path**: `/api/v1`

### Get User Notifications
```http
GET /api/v1/notifications/{user_id}?status=sent&limit=50
```

**Response**: `200 OK`
```json
[
  {
    "id": 1,
    "notification_id": "notif-123",
    "event_type": "workout.recorded",
    "channel": "console",
    "status": "sent",
    "created_at": "2024-01-01T00:00:00Z",
    "payload": {
      "message": "Workout submitted successfully"
    }
  }
]
```

### Send Test Notification
```http
POST /api/v1/notifications/send-test/{user_id}
Content-Type: application/json

{
  "event_type": "test_event",
  "payload": {
    "message": "Test notification"
  },
  "channel": "console"
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Email already registered"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid authentication credentials"
}
```

### 403 Forbidden
```json
{
  "detail": "HR admin access required"
}
```

### 404 Not Found
```json
{
  "detail": "Workout not found"
}
```

### 429 Too Many Requests
```json
{
  "detail": "Rate limit exceeded: 60 requests per minute",
  "error": "rate_limit_exceeded"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Rate Limiting

- **Default**: 60 requests per minute
- **Auth Service**: 30 requests per minute (stricter)
- **Response Headers**:
  - `X-RateLimit-Limit`: Request limit
  - `X-RateLimit-Remaining`: Remaining requests
  - `Retry-After`: Seconds to wait before retry

---

## WebSocket API

### Notification WebSocket
```javascript
const ws = new WebSocket('ws://localhost:8030/ws');

ws.onmessage = (event) => {
  const notification = JSON.parse(event.data);
  console.log('Notification:', notification);
};
```

**Message Format:**
```json
{
  "type": "notification",
  "data": {
    "notification_id": "notif-123",
    "event_type": "achievement.unlocked",
    "message": "You unlocked an achievement!",
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

---

## Interactive Documentation

All services provide interactive Swagger UI:

- **Auth**: http://localhost:8012/docs
- **Workout**: http://localhost:8010/docs
- **Achievement**: http://localhost:8011/docs
- **Leaderboard**: http://localhost:8020/docs
- **Notification**: http://localhost:8030/docs

---

## OpenAPI Specs

OpenAPI specifications are available at:

- `/openapi.json` - JSON format
- `/openapi.yaml` - YAML format (if configured)

Generate all specs:
```bash
python scripts/generate-openapi-specs.py
```

---

## SDK Generation

Generate client SDKs from OpenAPI specs:

```bash
# TypeScript
openapi-generator generate -i contracts/openapi/auth-service.yaml \
  -g typescript-axios -o clients/typescript/auth

# Python
openapi-generator generate -i contracts/openapi/auth-service.yaml \
  -g python -o clients/python/auth
```

---

## Best Practices

1. **Always use HTTPS in production**
2. **Store tokens securely** (not in localStorage for production)
3. **Handle rate limiting** gracefully
4. **Implement retry logic** with exponential backoff
5. **Validate responses** before using data
6. **Use connection pooling** for HTTP clients
7. **Monitor API usage** and errors

---

## Support

For API issues:
- Check service health endpoints
- Review service logs
- Check circuit breaker state
- Verify authentication token

