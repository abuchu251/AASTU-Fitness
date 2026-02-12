"""Auth service main entry point."""
import os
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Add shared-resilience to path
project_root = Path(__file__).parent.parent
shared_resilience_path = project_root / "shared-resilience"
if str(shared_resilience_path) not in sys.path:
    sys.path.insert(0, str(shared_resilience_path))

from rate_limiter import rate_limit_middleware

from app.api import router
from app.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    await init_db()
    yield


app = FastAPI(
    title="Auth Service",
    description="Authentication and authorization service",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting (stricter for auth endpoints)
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))  # 30 requests per minute for auth
app.add_middleware(
    rate_limit_middleware(
        requests_per_minute=RATE_LIMIT_PER_MINUTE,
        requests_per_hour=500,
        requests_per_day=5000
    )
)

app.include_router(router, prefix="/api/v1/auth")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "auth"}






