"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings."""

    # App
    app_name: str = "VidSynth"
    app_version: str = "2.0.0"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Paths
    upload_dir: Path = Path("uploads")
    output_dir: Path = Path("outputs")

    # Whisper
    whisper_model: str = "base"  # tiny, base, small, medium, large
    whisper_device: str = "cpu"  # cpu or cuda

    # Summarization
    summarizer_model: str = "facebook/bart-large-cnn"
    max_summary_length: int = 300
    min_summary_length: int = 80

    # Scene Detection
    scene_threshold: float = 27.0  # ContentDetector threshold
    min_scene_length_seconds: float = 2.0

    # Processing
    max_upload_size_mb: int = 500
    max_concurrent_jobs: int = 3
    keyframe_quality: int = 85  # JPEG quality for extracted keyframes

    # Database
    database_url: str = "sqlite+aiosqlite:///./vidsynth.db"

    # Auth — JWT
    jwt_secret_key: str = "vidsynth-dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    # Rate Limiting
    rate_limit_per_minute: int = 30
    rate_limit_upload_per_hour: int = 10

    # Redis (caching layer)
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600  # 1 hour default

    # Notifications
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@vidsynth.dev"
    webhook_timeout: int = 10

    # YouTube Ingest
    max_youtube_duration_minutes: int = 120

    # Semantic Search
    embedding_model: str = "all-MiniLM-L6-v2"

    # Sentiment Analysis
    sentiment_model: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"

    # Speaker Diarization
    diarization_enabled: bool = True

    model_config = {"env_prefix": "VIDSYNTH_", "env_file": ".env"}

    def setup_dirs(self) -> None:
        """Create upload and output directories if they don't exist."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
