"""YouTube video download and ingestion via yt-dlp."""

import subprocess
from pathlib import Path

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def validate_youtube_url(url: str) -> bool:
    """Check if a URL is a valid YouTube URL."""
    import re

    patterns = [
        r"^https?://(www\.)?youtube\.com/watch\?v=[\w-]+",
        r"^https?://youtu\.be/[\w-]+",
        r"^https?://(www\.)?youtube\.com/shorts/[\w-]+",
    ]
    return any(re.match(p, url) for p in patterns)


def get_video_info(url: str) -> dict:
    """Get video metadata without downloading."""
    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "--dump-json",
                "--no-download",
                "--no-playlist",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise RuntimeError(f"yt-dlp info failed: {result.stderr[:200]}")

        import json

        info = json.loads(result.stdout)
        return {
            "title": info.get("title", "Unknown"),
            "duration": info.get("duration", 0),
            "uploader": info.get("uploader", "Unknown"),
            "thumbnail": info.get("thumbnail", ""),
            "description": info.get("description", "")[:500],
            "view_count": info.get("view_count", 0),
        }
    except subprocess.TimeoutExpired:
        raise RuntimeError("Timed out fetching video info")


def download_video(url: str, output_dir: Path) -> tuple[Path, dict]:
    """Download a YouTube video to the specified directory.

    Returns (video_path, metadata_dict).
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get info first to validate duration
    info = get_video_info(url)
    max_seconds = settings.max_youtube_duration_minutes * 60

    if info["duration"] > max_seconds:
        raise ValueError(
            f"Video too long ({info['duration']}s). "
            f"Max: {settings.max_youtube_duration_minutes} minutes."
        )

    # Download best quality up to 1080p
    output_template = str(output_dir / "%(id)s.%(ext)s")
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f", "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "--merge-output-format", "mp4",
        "-o", output_template,
        "--no-overwrites",
        url,
    ]

    logger.info("Downloading YouTube video: %s", url)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp download failed: {result.stderr[:300]}")

    # Find the downloaded file
    video_files = list(output_dir.glob("*.mp4"))
    if not video_files:
        # Try other extensions
        video_files = list(output_dir.glob("*.mkv")) + list(output_dir.glob("*.webm"))

    if not video_files:
        raise RuntimeError("Download completed but no video file found")

    video_path = video_files[0]
    logger.info("Downloaded to %s (%d bytes)", video_path, video_path.stat().st_size)

    return video_path, info
