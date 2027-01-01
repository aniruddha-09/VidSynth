"""Async SQLite database setup with SQLAlchemy."""

import sqlalchemy
from databases import Database
from sqlalchemy import MetaData

from app.core.config import settings

metadata = MetaData()

# Users table — authentication
users_table = sqlalchemy.Table(
    "users",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.String, primary_key=True),
    sqlalchemy.Column("email", sqlalchemy.String, unique=True, nullable=False),
    sqlalchemy.Column("username", sqlalchemy.String, unique=True, nullable=False),
    sqlalchemy.Column("hashed_password", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("is_active", sqlalchemy.Boolean, default=True),
    sqlalchemy.Column(
        "created_at",
        sqlalchemy.DateTime,
        server_default=sqlalchemy.func.now(),
    ),
)

# Jobs table — tracks each video processing job
jobs_table = sqlalchemy.Table(
    "jobs",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.String, primary_key=True),
    sqlalchemy.Column("user_id", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("filename", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("original_filename", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("file_size", sqlalchemy.Integer, nullable=False),
    sqlalchemy.Column("duration_seconds", sqlalchemy.Float, nullable=True),
    sqlalchemy.Column("status", sqlalchemy.String, nullable=False, default="pending"),
    sqlalchemy.Column("progress", sqlalchemy.Float, default=0.0),
    sqlalchemy.Column("current_step", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("error_message", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("result_json", sqlalchemy.Text, nullable=True),
    sqlalchemy.Column("source_url", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("share_token", sqlalchemy.String, nullable=True, unique=True),
    sqlalchemy.Column("custom_prompt", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("webhook_url", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("notification_email", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("batch_id", sqlalchemy.String, nullable=True),
    sqlalchemy.Column(
        "created_at",
        sqlalchemy.DateTime,
        server_default=sqlalchemy.func.now(),
    ),
    sqlalchemy.Column(
        "updated_at",
        sqlalchemy.DateTime,
        server_default=sqlalchemy.func.now(),
        onupdate=sqlalchemy.func.now(),
    ),
)

# Analytics table — usage tracking
analytics_table = sqlalchemy.Table(
    "analytics",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True, autoincrement=True),
    sqlalchemy.Column("user_id", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("job_id", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("event_type", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("event_data", sqlalchemy.Text, nullable=True),
    sqlalchemy.Column("processing_time_ms", sqlalchemy.Integer, nullable=True),
    sqlalchemy.Column(
        "created_at",
        sqlalchemy.DateTime,
        server_default=sqlalchemy.func.now(),
    ),
)

database = Database(settings.database_url)

engine = sqlalchemy.create_engine(
    settings.database_url.replace("+aiosqlite", ""),
    connect_args={"check_same_thread": False},
)


def create_tables() -> None:
    """Create all tables."""
    metadata.create_all(engine)
