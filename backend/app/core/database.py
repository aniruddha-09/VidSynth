"""Async SQLite database setup with SQLAlchemy."""

import sqlalchemy
from databases import Database
from sqlalchemy import MetaData

from app.core.config import settings

metadata = MetaData()

# Jobs table — tracks each video processing job
jobs_table = sqlalchemy.Table(
    "jobs",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.String, primary_key=True),
    sqlalchemy.Column("filename", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("original_filename", sqlalchemy.String, nullable=False),
    sqlalchemy.Column("file_size", sqlalchemy.Integer, nullable=False),
    sqlalchemy.Column("duration_seconds", sqlalchemy.Float, nullable=True),
    sqlalchemy.Column("status", sqlalchemy.String, nullable=False, default="pending"),
    sqlalchemy.Column("progress", sqlalchemy.Float, default=0.0),
    sqlalchemy.Column("current_step", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("error_message", sqlalchemy.String, nullable=True),
    sqlalchemy.Column("result_json", sqlalchemy.Text, nullable=True),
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

database = Database(settings.database_url)

engine = sqlalchemy.create_engine(
    settings.database_url.replace("+aiosqlite", ""),
    connect_args={"check_same_thread": False},
)


def create_tables() -> None:
    """Create all tables."""
    metadata.create_all(engine)
