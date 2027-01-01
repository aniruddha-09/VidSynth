"""Video processing orchestration pipeline."""

import asyncio
import json
import traceback
from pathlib import Path

from app.core.config import settings
from app.core.database import database, jobs_table
from app.models.schemas import VideoResult
from app.services.progress import progress_manager
from app.services.scene_detection import detect_scenes, extract_keyframes
from app.services.summarization import build_full_summary, generate_chapters
from app.services.transcription import extract_audio, transcribe
from app.utils.file_utils import get_video_duration
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Semaphore to limit concurrent jobs
_semaphore = asyncio.Semaphore(settings.max_concurrent_jobs)


async def _update_job(
    job_id: str,
    status: str,
    progress: float,
    step: str,
    error: str | None = None,
    result_json: str | None = None,
) -> None:
    """Update job status in the database and broadcast via WebSocket."""
    values: dict = {
        "status": status,
        "progress": progress,
        "current_step": step,
    }
    if error is not None:
        values["error_message"] = error
    if result_json is not None:
        values["result_json"] = result_json

    query = jobs_table.update().where(jobs_table.c.id == job_id).values(**values)
    await database.execute(query)

    await progress_manager.broadcast(
        job_id=job_id,
        status=status,
        progress=progress,
        step=step,
        message=error,
    )


async def process_video(job_id: str, video_path: Path) -> None:
    """Run the full analysis pipeline for a video.

    Steps:
      1. Extract audio (FFmpeg)
      2. Transcribe speech (Whisper)
      3. Detect scenes (PySceneDetect)
      4. Extract keyframes (OpenCV)
      5. Generate chapters
      6. Summarize content
    """
    async with _semaphore:
        output_dir = settings.output_dir / job_id
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Step 1: Extract audio
            await _update_job(job_id, "processing", 5.0, "Extracting audio")
            audio_path = await asyncio.to_thread(
                extract_audio, video_path, output_dir
            )

            # Step 2: Transcribe
            await _update_job(job_id, "processing", 15.0, "Transcribing speech")
            transcript = await asyncio.to_thread(transcribe, audio_path)

            # Step 3: Detect scenes
            await _update_job(job_id, "processing", 50.0, "Detecting scenes")
            scene_boundaries = await asyncio.to_thread(
                detect_scenes, video_path
            )

            # Step 4: Extract keyframes
            await _update_job(job_id, "processing", 60.0, "Extracting keyframes")
            keyframes_dir = output_dir / "keyframes"
            scenes = await asyncio.to_thread(
                extract_keyframes, video_path, scene_boundaries, keyframes_dir
            )

            # Step 5: Generate chapters
            await _update_job(job_id, "processing", 70.0, "Generating chapters")
            chapters = await asyncio.to_thread(
                generate_chapters, transcript, scenes
            )

            # Step 6: Summarize
            await _update_job(job_id, "processing", 85.0, "Summarizing content")
            summary = await asyncio.to_thread(
                build_full_summary, transcript, scenes, chapters
            )

            # Get duration
            duration = get_video_duration(video_path) or 0.0
            word_count = len(transcript.full_text.split())

            result = VideoResult(
                transcript=transcript,
                scenes=scenes,
                chapters=chapters,
                summary=summary,
                duration_seconds=duration,
                word_count=word_count,
            )

            # Store result
            result_json = result.model_dump_json()
            await _update_job(
                job_id, "completed", 100.0, "Done", result_json=result_json
            )

            # Update duration
            await database.execute(
                jobs_table.update()
                .where(jobs_table.c.id == job_id)
                .values(duration_seconds=duration)
            )

            logger.info(
                "Job %s completed: %d words, %d scenes, %d chapters",
                job_id,
                word_count,
                len(scenes),
                len(chapters),
            )

        except Exception as e:
            error_msg = f"{type(e).__name__}: {e}"
            logger.error("Job %s failed: %s", job_id, error_msg)
            logger.debug(traceback.format_exc())
            await _update_job(job_id, "failed", 0.0, "Error", error=error_msg)

        finally:
            await progress_manager.close_all(job_id)
