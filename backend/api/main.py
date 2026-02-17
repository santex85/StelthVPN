"""FastAPI main application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from backend.core.database import init_db, close_db
from backend.core.redis_client import init_redis, close_redis
from backend.core.scheduler import start_scheduler, stop_scheduler
from backend.core.logging_config import setup_logging
from backend.api.routes import webhooks, admin, subscription, admin_web
from backend.api.middleware import LoggingMiddleware, RateLimitMiddleware
import logging

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    await init_redis()
    await init_db()
    start_scheduler()
    logger.info("Application started")
    yield
    # Shutdown
    stop_scheduler()
    await close_redis()
    await close_db()
    logger.info("Application stopped")


app = FastAPI(
    title="StealthVPN API",
    description="API for StealthVPN service",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging middleware
app.add_middleware(LoggingMiddleware)

# Rate limiting middleware
app.add_middleware(RateLimitMiddleware, requests_per_minute=60)

# Include routers
app.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(subscription.router, prefix="/api/subscription", tags=["subscription"])
app.include_router(admin_web.router, prefix="/admin", tags=["admin-web"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "StealthVPN API", "status": "running"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}
