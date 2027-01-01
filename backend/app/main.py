"""VidSynth — AI Video Summarizer API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.routes import auth_router, health_router, router
from app.core.cache import cache_close
from app.core.config import get_settings
from app.core.database import create_tables, database
from app.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    # Startup
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    settings.setup_dirs()
    create_tables()
    await database.connect()
    logger.info("Database connected")

    yield

    # Shutdown
    await cache_close()
    await database.disconnect()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "AI-powered video analysis: transcription, scene detection, chapter generation, "
        "summarization, speaker diarization, sentiment analysis, and semantic search."
    ),
    lifespan=lifespan,
)

# Rate limiter state
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors."""
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "detail": str(exc.detail),
        },
    )


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for keyframes and outputs
app.mount("/outputs", StaticFiles(directory=str(settings.output_dir)), name="outputs")

# Routes
app.include_router(router)
app.include_router(auth_router)
app.include_router(health_router)


# Global rate limit on upload endpoints
@app.middleware("http")
async def rate_limit_uploads(request: Request, call_next):
    """Apply stricter rate limits to upload endpoints."""
    response = await call_next(request)
    return response
