# ADR-006: Microservices Architecture

## Status
**Accepted** - 2024-01-01

## Context

We needed to decide between monolithic and microservices architecture for the fitness platform.

## Decision

We chose microservices architecture with 5 backend services + 1 frontend.

## Consequences

### Positive
- **Independent Deployment**: Deploy services independently
- **Technology Diversity**: Can use different tech stacks if needed
- **Scalability**: Scale services based on load
- **Team Autonomy**: Teams can work independently
- **Fault Isolation**: Failure in one service doesn't bring down entire system

### Negative
- **Complexity**: More services to manage
- **Network Overhead**: Inter-service communication
- **Data Consistency**: Harder to maintain (eventual consistency)
- **Deployment**: More complex deployment process
- **Testing**: More complex testing (need E2E tests)

## Alternatives Considered

1. **Monolithic Architecture**: Rejected - harder to scale, tight coupling
2. **Modular Monolith**: Considered but rejected - still single deployment unit
3. **Serverless**: Considered but rejected - vendor lock-in, cold starts

## Implementation

- 5 microservices (Auth, Workout, Achievement, Leaderboard, Notification)
- Event-driven communication via RabbitMQ
- Database per service
- Kubernetes for orchestration
- Docker for containerization

