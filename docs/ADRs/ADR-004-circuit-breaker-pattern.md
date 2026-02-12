# ADR-004: Circuit Breaker Pattern

## Status
**Accepted** - 2024-01-01

## Context

Services need to handle failures gracefully. When a database or RabbitMQ is down, services should fail fast rather than hanging or retrying indefinitely.

## Decision

We implemented the Circuit Breaker pattern using a custom `SimpleCircuitBreaker` class in the `shared-resilience` module.

## Consequences

### Positive
- **Prevents Cascading Failures**: Stops requests when service is down
- **Faster Failure Detection**: Fails fast instead of waiting
- **Automatic Recovery**: Tests recovery automatically
- **Better User Experience**: Clear error messages

### Negative
- **Additional Complexity**: More code to maintain
- **State Management**: Need to track circuit state
- **Configuration**: Need to tune thresholds

## Alternatives Considered

1. **Simple Retry Logic**: Rejected - doesn't prevent cascading failures
2. **Timeout Only**: Rejected - doesn't learn from failures
3. **External Circuit Breaker Service**: Rejected - unnecessary overhead

## Implementation

- Failure threshold: 5 failures
- Recovery timeout: 30 seconds
- States: CLOSED → OPEN → HALF_OPEN → CLOSED
- Applied to: Database operations, RabbitMQ operations

