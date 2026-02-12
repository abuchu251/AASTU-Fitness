# ADR-002: RabbitMQ over Kafka

## Status
**Accepted** - 2024-01-01

## Context

We needed a message broker for event-driven communication. Two main options were RabbitMQ and Apache Kafka.

## Decision

We chose RabbitMQ over Kafka for the following reasons:

1. **Simplicity**: Easier to set up and operate
2. **Feature Set**: Sufficient for our needs (topic exchanges, DLX, routing)
3. **Resource Usage**: Lower memory and CPU requirements
4. **Management UI**: Built-in web management interface
5. **Team Familiarity**: Team has more experience with RabbitMQ

## Consequences

### Positive
- **Easier Setup**: Quick to deploy and configure
- **Lower Overhead**: Less resource intensive
- **Better for Our Scale**: Handles our expected load easily
- **Management UI**: Easy to monitor and debug

### Negative
- **Lower Throughput**: Kafka can handle higher message rates
- **Less Scalability**: Kafka scales better for very high volumes
- **No Built-in Stream Processing**: Would need separate tools

## Alternatives Considered

1. **Apache Kafka**: Rejected - too complex for our needs, overkill
2. **Redis Streams**: Rejected - less feature-rich, harder to manage
3. **AWS SQS/SNS**: Rejected - vendor lock-in, not needed for on-premise

## When to Reconsider

- If message volume exceeds 100K messages/second
- If we need stream processing capabilities
- If we move to cloud and want managed service

