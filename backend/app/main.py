"""VidSynth — AI Video Summarizer API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import health_router, router
from app.core.config import settings
from app.core.database import create_tables, database
from app.utils.logger import get_logger

logger = get_logger(__name__)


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
    await database.disconnect()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered video analysis: transcription, scene detection, chapter generation, and summarization.",
    lifespan=lifespan,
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
app.include_router(health_router)
