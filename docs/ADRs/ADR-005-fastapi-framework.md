# ADR-005: FastAPI Framework

## Status
**Accepted** - 2024-01-01

## Context

We needed a Python web framework for building REST APIs. Options included Flask, Django, FastAPI, and others.

## Decision

We chose FastAPI for all microservices.

## Consequences

### Positive
- **Performance**: Very fast (comparable to Node.js)
- **Type Safety**: Built-in type hints and validation
- **Auto Documentation**: OpenAPI/Swagger docs generated automatically
- **Async Support**: Native async/await support
- **Modern**: Built on modern Python features
- **Easy to Learn**: Simple and intuitive API

### Negative
- **Newer Framework**: Less mature than Django/Flask
- **Smaller Ecosystem**: Fewer third-party packages
- **Documentation**: Less comprehensive than Django

## Alternatives Considered

1. **Django**: Rejected - too heavy, synchronous by default
2. **Flask**: Rejected - no built-in async, manual OpenAPI docs
3. **Tornado**: Rejected - less modern, smaller community

## Implementation

- FastAPI 0.109+ for all services
- Pydantic for request/response validation
- Uvicorn as ASGI server
- Automatic OpenAPI generation

