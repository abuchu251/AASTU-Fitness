# ADR-001: Event-Driven Architecture

## Status
**Accepted** - 2024-01-01

## Context

The fitness platform needs to process multiple types of events (workouts, achievements, notifications) that trigger actions across different services. We needed a way to decouple services and enable asynchronous processing.

## Decision

We adopted an event-driven architecture using RabbitMQ as the message broker. Services communicate through events published to a topic exchange, with consumers subscribing to relevant event types.

## Consequences

### Positive
- **Loose Coupling**: Services don't need to know about each other
- **Scalability**: Can scale consumers independently
- **Resilience**: Failed messages go to DLQ, can be retried
- **Flexibility**: Easy to add new consumers without modifying publishers
- **Async Processing**: Non-blocking operations

### Negative
- **Complexity**: More moving parts to manage
- **Eventual Consistency**: Data may be temporarily inconsistent
- **Debugging**: Harder to trace requests across services
- **Message Ordering**: No guarantee of message order (though not needed for our use case)

## Alternatives Considered

1. **Synchronous HTTP Calls**: Rejected - tight coupling, blocking operations
2. **Kafka**: Rejected - overkill for our scale, more complex setup
3. **Redis Streams**: Rejected - less feature-rich than RabbitMQ, harder to manage

## Implementation

- Topic Exchange: `fitness-events`
- Routing Keys: `workout.recorded`, `achievement.unlocked`
- Dead Letter Exchange: `fitness-events-dlx`
- Consumers: Achievement Engine, Analytics Service, Notification Service

