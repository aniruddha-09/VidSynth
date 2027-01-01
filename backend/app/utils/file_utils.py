"""File handling utilities."""

import hashlib
import subprocess
import uuid
from pathlib import Path

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv", ".m4v"}
ALLOWED_MIME_TYPES = {
    "video/mp4",
    "video/x-matroska",
    "video/avi",
    "video/quicktime",
    "video/webm",
    "video/x-flv",
    "video/x-ms-wmv",
}


def generate_job_id() -> str:
    """Generate a unique job ID."""
    return uuid.uuid4().hex[:12]


def validate_extension(filename: str) -> bool:
    """Check if file extension is allowed."""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def get_safe_filename(job_id: str, original: str) -> str:
    """Generate a safe filename preserving the original extension."""
    ext = Path(original).suffix.lower()
    return f"{job_id}{ext}"


def get_video_duration(filepath: Path) -> float | None:
    """Get video duration in seconds using ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(filepath),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except (subprocess.TimeoutExpired, ValueError) as e:
        logger.warning("Failed to get duration for %s: %s", filepath, e)
    return None


def compute_file_hash(filepath: Path, chunk_size: int = 8192) -> str:
    """Compute SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(chunk_size):
            sha256.update(chunk)
    return sha256.hexdigest()


def cleanup_job_files(job_id: str) -> None:
    """Remove all files associated with a job."""
    for directory in [settings.upload_dir, settings.output_dir]:
        job_dir = directory / job_id
        if job_dir.exists():
            import shutil

            shutil.rmtree(job_dir, ignore_errors=True)
            logger.info("Cleaned up %s", job_dir)
