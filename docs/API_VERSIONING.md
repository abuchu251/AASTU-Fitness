# API Versioning Guide

## Overview

API versioning allows us to evolve APIs without breaking existing clients.

## Versioning Strategy

We use **URL path versioning**:
- `/api/v1/...` - Version 1 (current)
- `/api/v2/...` - Version 2 (future)

## Implementation

### FastAPI Versioning

```python
from fastapi import APIRouter

# Version 1 router
v1_router = APIRouter(prefix="/api/v1")

# Version 2 router (when needed)
v2_router = APIRouter(prefix="/api/v2")

# Include routers
app.include_router(v1_router)
# app.include_router(v2_router)  # When v2 is ready
```

### Example: Auth Service

```python
# app/api/v1/auth.py
from fastapi import APIRouter

v1_router = APIRouter(prefix="/api/v1/auth", tags=["auth-v1"])

@v1_router.post("/register")
async def register_v1(...):
    # Version 1 implementation
    pass

# app/api/v2/auth.py (future)
from fastapi import APIRouter

v2_router = APIRouter(prefix="/api/v2/auth", tags=["auth-v2"])

@v2_router.post("/register")
async def register_v2(...):
    # Version 2 implementation with improvements
    pass
```

## Version Lifecycle

1. **Development**: New version in development
2. **Beta**: Available for testing
3. **Stable**: Production-ready
4. **Deprecated**: Will be removed in future
5. **Removed**: No longer available

## Deprecation Process

1. Announce deprecation (6 months notice)
2. Mark endpoints as deprecated
3. Provide migration guide
4. Monitor usage
5. Remove after deprecation period

## Best Practices

1. **Maintain backward compatibility** when possible
2. **Document breaking changes** clearly
3. **Provide migration guides** for major versions
4. **Monitor version usage** to plan deprecations
5. **Support multiple versions** during transition

## Current Versions

- **v1**: Current stable version
- All services use `/api/v1/` prefix

## Migration Example

### From v1 to v2

```python
# v1 endpoint (deprecated)
@v1_router.post("/register", deprecated=True)
async def register_v1(...):
    # Old implementation
    pass

# v2 endpoint (new)
@v2_router.post("/register")
async def register_v2(...):
    # New implementation
    pass
```

## Version Headers (Alternative)

Some APIs use headers for versioning:
```
Accept: application/vnd.fitness-platform.v1+json
```

We use URL path versioning for simplicity.

