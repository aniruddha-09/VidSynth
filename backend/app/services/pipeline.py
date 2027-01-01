"""Video processing orchestration pipeline."""

import asyncio
import json
import traceback
from pathlib import Path

from app.core.config import get_settings
from app.core.database import database, jobs_table
from app.models.schemas import VideoResult
from app.services.progress import progress_manager
from app.services.scene_detection import detect_scenes, extract_keyframes
from app.services.summarization import build_full_summary, generate_chapters
from app.services.transcription import extract_audio, transcribe
from app.utils.file_utils import get_video_duration
from app.utils.logger import get_logger

logger = get_logger(__name__)

settings = get_settings()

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


async def process_video(
    job_id: str,
    video_path: Path,
    custom_prompt: str | None = None,
) -> None:
    """Run the full analysis pipeline for a video.

    Steps:
      1. Extract audio (FFmpeg)
      2. Transcribe speech (Whisper)
      3. Detect scenes (PySceneDetect)
      4. Extract keyframes (OpenCV)
      5. Speaker diarization (optional)
      6. Generate chapters
      7. Summarize content (with optional custom prompt)
      8. Sentiment analysis
      9. Build search index (FAISS)
      10. Auto-select thumbnail
      11. Generate word cloud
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
            await _update_job(job_id, "processing", 35.0, "Detecting scenes")
            scene_boundaries = await asyncio.to_thread(
                detect_scenes, video_path
            )

            # Step 4: Extract keyframes
            await _update_job(job_id, "processing", 42.0, "Extracting keyframes")
            keyframes_dir = output_dir / "keyframes"
            scenes = await asyncio.to_thread(
                extract_keyframes, video_path, scene_boundaries, keyframes_dir
            )

            # Step 5: Speaker diarization
            speakers = None
            if settings.diarization_enabled:
                try:
                    await _update_job(job_id, "processing", 48.0, "Diarizing speakers")
                    from app.services.diarization import diarize_audio

                    speakers_raw = await asyncio.to_thread(diarize_audio, audio_path)
                    if speakers_raw:
                        from app.models.schemas import SpeakerSegment

                        speakers = [
                            SpeakerSegment(**s) for s in speakers_raw
                        ]
                except Exception as e:
                    logger.warning("Diarization skipped: %s", e)

            # Step 6: Generate chapters
            await _update_job(job_id, "processing", 55.0, "Generating chapters")
            chapters = await asyncio.to_thread(
                generate_chapters, transcript, scenes
            )

            # Step 7: Summarize
            await _update_job(job_id, "processing", 65.0, "Summarizing content")
            summary = await asyncio.to_thread(
                build_full_summary, transcript, scenes, chapters, custom_prompt
            )

            # Step 8: Sentiment analysis
            sentiment = None
            try:
                await _update_job(job_id, "processing", 75.0, "Analyzing sentiment")
                from app.services.sentiment import (
                    analyze_sentiment,
                    compute_sentiment_summary,
                )

                segments_for_sentiment = [
                    {"start": s.start, "end": s.end, "text": s.text}
                    for s in transcript.segments
                ]
                sentiment_segments = await asyncio.to_thread(
                    analyze_sentiment, segments_for_sentiment
                )
                sentiment_summary = compute_sentiment_summary(sentiment_segments)

                from app.models.schemas import SegmentSentiment, SentimentSummary

                sentiment = SentimentSummary(
                    overall=sentiment_summary["overall"],
                    distribution=sentiment_summary["distribution"],
                    trend=sentiment_summary["trend"],
                    segments=[SegmentSentiment(**s) for s in sentiment_segments],
                )
            except Exception as e:
                logger.warning("Sentiment analysis skipped: %s", e)

            # Step 9: Build search index
            try:
                await _update_job(job_id, "processing", 82.0, "Building search index")
                from app.services.search import build_index

                segments_for_index = [
                    {"start": s.start, "end": s.end, "text": s.text}
                    for s in transcript.segments
                ]
                await asyncio.to_thread(build_index, job_id, segments_for_index)
            except Exception as e:
                logger.warning("Search index skipped: %s", e)

            # Step 10: Auto-select thumbnail
            thumbnail_path = None
            try:
                await _update_job(job_id, "processing", 88.0, "Selecting thumbnail")
                from app.services.thumbnail import select_best_thumbnail

                thumbnail_path = await asyncio.to_thread(
                    select_best_thumbnail, keyframes_dir, output_dir
                )
            except Exception as e:
                logger.warning("Thumbnail selection skipped: %s", e)

            # Step 11: Word cloud
            word_cloud = None
            try:
                await _update_job(job_id, "processing", 92.0, "Generating word cloud")
                from app.services.wordcloud_svc import generate_word_frequencies

                wc_data = await asyncio.to_thread(
                    generate_word_frequencies, transcript.full_text
                )
                if wc_data:
                    from app.models.schemas import WordFrequency

                    word_cloud = [WordFrequency(**w) for w in wc_data]
            except Exception as e:
                logger.warning("Word cloud skipped: %s", e)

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
                speakers=speakers,
                sentiment=sentiment,
                thumbnail_path=thumbnail_path,
                word_cloud=word_cloud,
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

            # Send notifications
            try:
                row = await database.fetch_one(
                    jobs_table.select().where(jobs_table.c.id == job_id)
                )
                if row:
                    from app.services.notifications import notify_job_completion

                    await notify_job_completion(
                        job_id=job_id,
                        filename=row["original_filename"],
                        status="completed",
                        summary=summary.summary,
                        webhook_url=row.get("webhook_url"),
                        notification_email=row.get("notification_email"),
                    )
            except Exception as e:
                logger.warning("Notifications failed: %s", e)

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

            # Notify on failure too
            try:
                row = await database.fetch_one(
                    jobs_table.select().where(jobs_table.c.id == job_id)
                )
                if row:
                    from app.services.notifications import notify_job_completion

                    await notify_job_completion(
                        job_id=job_id,
                        filename=row["original_filename"],
                        status="failed",
                        webhook_url=row.get("webhook_url"),
                        notification_email=row.get("notification_email"),
                    )
            except Exception:
                pass

        finally:
            await progress_manager.close_all(job_id)
