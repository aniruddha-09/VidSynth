"""Video clip extraction around key moments."""

import subprocess
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)


def extract_clip(
    video_path: Path,
    start_time: float,
    end_time: float,
    output_path: Path,
    padding: float = 2.0,
) -> Path:
    """Extract a video clip between start and end times.

    Args:
        video_path: Source video file.
        start_time: Start of clip in seconds.
        end_time: End of clip in seconds.
        output_path: Where to save the clip.
        padding: Extra seconds before and after the clip.

    Returns:
        Path to the extracted clip.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    actual_start = max(0, start_time - padding)
    duration = (end_time + padding) - actual_start

    cmd = [
        "ffmpeg",
        "-ss", str(actual_start),
        "-i", str(video_path),
        "-t", str(duration),
        "-c:v", "libx264",
        "-c:a", "aac",
        "-preset", "fast",
        "-crf", "23",
        "-movflags", "+faststart",
        "-y",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"Clip extraction failed: {result.stderr[:300]}")

    logger.info(
        "Extracted clip: %.1f-%.1fs → %s",
        actual_start, actual_start + duration, output_path.name,
    )
    return output_path


def extract_key_clips(
    video_path: Path,
    chapters: list[dict],
    output_dir: Path,
    max_clips: int = 10,
) -> list[dict]:
    """Extract short clips around each chapter boundary.

    Returns list of clip metadata: [{"chapter": str, "path": str, "start": float, "end": float}]
    """
    clips_dir = output_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    clips = []
    for idx, chapter in enumerate(chapters[:max_clips]):
        clip_start = chapter.get("start_time", 0)
        clip_end = min(clip_start + 30, chapter.get("end_time", clip_start + 30))

        clip_name = f"clip_{idx + 1:03d}.mp4"
        clip_path = clips_dir / clip_name

        try:
            extract_clip(video_path, clip_start, clip_end, clip_path, padding=1.0)
            clips.append(
                {
                    "chapter": chapter.get("title", f"Clip {idx + 1}"),
                    "path": str(clip_path),
                    "start": round(clip_start, 2),
                    "end": round(clip_end, 2),
                }
            )
        except Exception as e:
            logger.warning("Clip %d extraction failed: %s", idx + 1, e)

    logger.info("Extracted %d clips", len(clips))
    return clips
