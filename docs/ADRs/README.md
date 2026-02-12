# Architecture Decision Records (ADRs)

## What are ADRs?

Architecture Decision Records document important architectural decisions, the context in which they were made, and the consequences.

---

## ADR Index

1. [ADR-001: Event-Driven Architecture](./ADR-001-event-driven-architecture.md)
2. [ADR-002: RabbitMQ over Kafka](./ADR-002-rabbitmq-over-kafka.md)
3. [ADR-003: Database per Service](./ADR-003-database-per-service.md)
4. [ADR-004: Circuit Breaker Pattern](./ADR-004-circuit-breaker-pattern.md)
5. [ADR-005: FastAPI Framework](./ADR-005-fastapi-framework.md)
6. [ADR-006: Microservices Architecture](./ADR-006-microservices-architecture.md)

---

## ADR Template

```markdown
# ADR-XXX: [Title]

## Status
[Proposed | Accepted | Deprecated | Superseded]

## Context
[Describe the issue motivating this decision]

## Decision
[State the decision]

## Consequences
[Positive and negative consequences]

## Alternatives Considered
[Other options considered]
```

---

## How to Create an ADR

1. Create new file: `docs/ADRs/ADR-XXX-title.md`
2. Use the template above
3. Update this README with the new ADR
4. Review with team
5. Mark as "Accepted" when approved

