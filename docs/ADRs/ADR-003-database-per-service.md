# ADR-003: Database per Service

## Status
**Accepted** - 2024-01-01

## Context

Following microservices best practices, we needed to decide on database strategy. Options were shared database vs. database per service.

## Decision

We implemented a database per service pattern:
- `authdb` for Auth Service
- `workoutdb` for Workout Service
- `achievementdb` for Achievement Engine
- `leaderboarddb` for Analytics Service
- `notificationdb` for Notification Service

## Consequences

### Positive
- **Service Independence**: Services can evolve independently
- **Technology Choice**: Can use different DB technologies if needed
- **Scalability**: Scale databases independently
- **Isolation**: Failure in one DB doesn't affect others
- **Security**: Better data isolation

### Negative
- **More Resources**: 5 databases instead of 1
- **Data Consistency**: Harder to maintain consistency across services
- **Complexity**: More databases to manage
- **Joins**: Can't do cross-service joins (use events instead)

## Alternatives Considered

1. **Shared Database**: Rejected - tight coupling, single point of failure
2. **Database per Schema**: Rejected - still shared infrastructure
3. **CQRS with Separate Read/Write DBs**: Considered but not needed yet

## Implementation

- All databases use PostgreSQL 15
- Each service has its own StatefulSet in Kubernetes
- Persistent volumes for data persistence
- Connection pooling for performance

