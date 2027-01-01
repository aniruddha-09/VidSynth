"""API route definitions."""

import asyncio
import json
import secrets
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse, PlainTextResponse, Response

from app.core.auth import get_current_user, register_user, require_user, authenticate_user
from app.core.cache import cache_delete, cache_get, cache_set
from app.core.config import get_settings
from app.core.database import analytics_table, database, jobs_table, users_table
from app.models.schemas import (
    AnalyticsSummary,
    BatchSubmitResponse,
    ClipInfo,
    ClipRequest,
    CustomPromptRequest,
    ExportRequest,
    JobListResponse,
    JobStatus,
    SearchRequest,
    SearchResponse,
    SearchResult,
    ShareLinkResponse,
    TokenResponse,
    UploadResponse,
    UserLogin,
    UserProfile,
    UserRegister,
    VideoResult,
    WordFrequency,
    YouTubeRequest,
)
from app.services.export import export_json, export_markdown, export_srt
from app.services.pipeline import process_video
from app.services.progress import progress_manager
from app.utils.file_utils import (
    cleanup_job_files,
    generate_job_id,
    get_safe_filename,
    validate_extension,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/v1", tags=["video"])


# ---------- Auth Routes ----------


auth_router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@auth_router.post("/register", response_model=TokenResponse)
async def register(data: UserRegister):
    """Register a new user account."""
    result = await register_user(data.email, data.username, data.password)
    return result


@auth_router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin):
    """Log in and receive a JWT token."""
    result = await authenticate_user(data.email, data.password)
    return result


@auth_router.get("/me", response_model=UserProfile)
async def get_me(user=Depends(require_user)):
    """Get current user profile."""
    return UserProfile(
        id=user["id"],
        email=user["email"],
        username=user["username"],
        is_active=user["is_active"],
        created_at=user["created_at"],
    )


# ---------- Upload ----------


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    """Upload a video file and start processing."""
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    if not validate_extension(file.filename):
        raise HTTPException(
            400,
            "Unsupported format. Allowed: mp4, mkv, avi, mov, webm, flv, wmv, m4v",
        )

    content = await file.read()
    file_size = len(content)

    if file_size > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            413, f"File too large. Max: {settings.max_upload_size_mb} MB"
        )

    job_id = generate_job_id()
    safe_name = get_safe_filename(job_id, file.filename)

    upload_dir = settings.upload_dir / job_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    video_path = upload_dir / safe_name

    with open(video_path, "wb") as f:
        f.write(content)

    user_id = user["id"] if user else None
    await database.execute(
        jobs_table.insert().values(
            id=job_id,
            filename=safe_name,
            original_filename=file.filename,
            file_size=file_size,
            status="pending",
            progress=0.0,
            user_id=user_id,
        )
    )

    background_tasks.add_task(process_video, job_id, video_path)

    logger.info("Job %s created for %s (%d bytes)", job_id, file.filename, file_size)

    return UploadResponse(
        id=job_id,
        message="Video uploaded. Processing started.",
        filename=file.filename,
    )


# ---------- YouTube Ingest ----------


@router.post("/youtube", response_model=UploadResponse)
async def ingest_youtube(
    data: YouTubeRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    """Download and process a YouTube video."""
    from app.services.youtube import download_video, get_video_info, validate_youtube_url

    if not validate_youtube_url(data.url):
        raise HTTPException(400, "Invalid YouTube URL")

    info = await asyncio.to_thread(get_video_info, data.url)
    if not info:
        raise HTTPException(400, "Could not fetch video info")

    duration = info.get("duration", 0)
    if duration > settings.max_youtube_duration_minutes * 60:
        raise HTTPException(
            400,
            f"Video too long ({duration // 60} min). Max: {settings.max_youtube_duration_minutes} min",
        )

    job_id = generate_job_id()
    upload_dir = settings.upload_dir / job_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    video_path = await asyncio.to_thread(download_video, data.url, upload_dir)
    if not video_path:
        raise HTTPException(500, "Failed to download video")

    title = info.get("title", "youtube_video")
    user_id = user["id"] if user else None

    await database.execute(
        jobs_table.insert().values(
            id=job_id,
            filename=video_path.name,
            original_filename=title,
            file_size=video_path.stat().st_size,
            status="pending",
            progress=0.0,
            user_id=user_id,
            source_url=data.url,
            custom_prompt=data.custom_prompt,
            webhook_url=data.webhook_url,
            notification_email=data.notification_email,
        )
    )

    background_tasks.add_task(process_video, job_id, video_path, data.custom_prompt)

    return UploadResponse(
        id=job_id,
        message=f"YouTube video '{title}' queued for processing.",
        filename=title,
    )


# ---------- Batch Processing ----------


@router.post("/batch", response_model=BatchSubmitResponse)
async def batch_upload(
    files: list[UploadFile],
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    """Upload multiple videos for batch processing."""
    if len(files) > 20:
        raise HTTPException(400, "Max 20 files per batch")

    batch_id = f"batch_{secrets.token_hex(8)}"
    job_ids: list[str] = []
    user_id = user["id"] if user else None

    for file in files:
        if not file.filename or not validate_extension(file.filename):
            continue

        content = await file.read()
        file_size = len(content)

        if file_size > settings.max_upload_size_mb * 1024 * 1024:
            continue

        job_id = generate_job_id()
        safe_name = get_safe_filename(job_id, file.filename)

        upload_dir = settings.upload_dir / job_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        video_path = upload_dir / safe_name

        with open(video_path, "wb") as f:
            f.write(content)

        await database.execute(
            jobs_table.insert().values(
                id=job_id,
                filename=safe_name,
                original_filename=file.filename,
                file_size=file_size,
                status="pending",
                progress=0.0,
                user_id=user_id,
                batch_id=batch_id,
            )
        )

        background_tasks.add_task(process_video, job_id, video_path)
        job_ids.append(job_id)

    if not job_ids:
        raise HTTPException(400, "No valid video files in batch")

    return BatchSubmitResponse(batch_id=batch_id, job_ids=job_ids, total=len(job_ids))


@router.get("/batch/{batch_id}")
async def get_batch_status(batch_id: str):
    """Get status of all jobs in a batch."""
    rows = await database.fetch_all(
        jobs_table.select()
        .where(jobs_table.c.batch_id == batch_id)
        .order_by(jobs_table.c.created_at)
    )
    if not rows:
        raise HTTPException(404, "Batch not found")

    jobs = [
        JobStatus(
            id=row["id"],
            filename=row["original_filename"],
            status=row["status"],
            progress=row["progress"] or 0.0,
            current_step=row["current_step"],
            error_message=row["error_message"],
            created_at=row["created_at"],
            duration_seconds=row["duration_seconds"],
            batch_id=row["batch_id"],
        )
        for row in rows
    ]

    return {"batch_id": batch_id, "jobs": [j.model_dump() for j in jobs], "total": len(jobs)}


# ---------- Jobs ----------


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user=Depends(get_current_user),
):
    """List all processing jobs, most recent first."""
    query = (
        jobs_table.select()
        .order_by(jobs_table.c.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = await database.fetch_all(query)

    count_query = jobs_table.count()
    total = await database.fetch_val(count_query)

    jobs = [
        JobStatus(
            id=row["id"],
            filename=row["original_filename"],
            status=row["status"],
            progress=row["progress"] or 0.0,
            current_step=row["current_step"],
            error_message=row["error_message"],
            created_at=row["created_at"],
            duration_seconds=row["duration_seconds"],
            source_url=row.get("source_url"),
            share_token=row.get("share_token"),
            batch_id=row.get("batch_id"),
        )
        for row in rows
    ]

    return JobListResponse(jobs=jobs, total=total or 0)


@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str):
    """Get status of a specific job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")

    return JobStatus(
        id=row["id"],
        filename=row["original_filename"],
        status=row["status"],
        progress=row["progress"] or 0.0,
        current_step=row["current_step"],
        error_message=row["error_message"],
        created_at=row["created_at"],
        duration_seconds=row["duration_seconds"],
        source_url=row.get("source_url"),
        share_token=row.get("share_token"),
        batch_id=row.get("batch_id"),
    )


@router.get("/jobs/{job_id}/result")
async def get_result(job_id: str):
    """Get the full analysis result for a completed job."""
    # Check cache first
    cached = await cache_get(f"result:{job_id}")
    if cached:
        return json.loads(cached)

    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed":
        raise HTTPException(400, f"Job is {row['status']}, not completed")
    if not row["result_json"]:
        raise HTTPException(500, "Result data missing")

    result = json.loads(row["result_json"])
    await cache_set(f"result:{job_id}", row["result_json"])
    return result


@router.get("/jobs/{job_id}/transcript")
async def get_transcript(job_id: str):
    """Get only the transcript from a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    return result.transcript.model_dump()


@router.get("/jobs/{job_id}/chapters")
async def get_chapters(job_id: str):
    """Get auto-generated chapters from a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    return [ch.model_dump() for ch in result.chapters]


@router.get("/jobs/{job_id}/summary")
async def get_summary(job_id: str):
    """Get the AI-generated summary from a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    return result.summary.model_dump()


# ---------- Sentiment ----------


@router.get("/jobs/{job_id}/sentiment")
async def get_sentiment(job_id: str):
    """Get sentiment analysis for a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    if not result.sentiment:
        raise HTTPException(404, "Sentiment data not available")

    return result.sentiment.model_dump()


# ---------- Semantic Search ----------


@router.post("/jobs/{job_id}/search", response_model=SearchResponse)
async def search_transcript(job_id: str, request: SearchRequest):
    """Semantic search within a video's transcript."""
    from app.services.search import search_transcript as do_search

    results = await asyncio.to_thread(do_search, job_id, request.query, request.top_k)
    return SearchResponse(
        query=request.query,
        results=[SearchResult(**r) for r in results],
    )


# ---------- Word Cloud ----------


@router.get("/jobs/{job_id}/wordcloud")
async def get_wordcloud(job_id: str):
    """Get word cloud data for a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    if not result.word_cloud:
        raise HTTPException(404, "Word cloud data not available")

    return [w.model_dump() for w in result.word_cloud]


# ---------- Speakers ----------


@router.get("/jobs/{job_id}/speakers")
async def get_speakers(job_id: str):
    """Get speaker diarization for a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    if not result.speakers:
        raise HTTPException(404, "Speaker data not available")

    return [s.model_dump() for s in result.speakers]


# ---------- Custom Prompt Re-summarize ----------


@router.post("/jobs/{job_id}/resummarize")
async def resummarize(
    job_id: str,
    request: CustomPromptRequest,
    background_tasks: BackgroundTasks,
):
    """Re-summarize a completed job with a custom prompt."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])

    from app.services.summarization import build_full_summary

    new_summary = await asyncio.to_thread(
        build_full_summary,
        result.transcript,
        result.scenes,
        result.chapters,
        request.prompt,
    )

    # Update stored result
    result.summary = new_summary
    new_json = result.model_dump_json()
    await database.execute(
        jobs_table.update().where(jobs_table.c.id == job_id).values(
            result_json=new_json, custom_prompt=request.prompt
        )
    )
    await cache_delete(f"result:{job_id}")

    return new_summary.model_dump()


# ---------- Clip Extraction ----------


@router.post("/jobs/{job_id}/clip")
async def extract_clip_endpoint(job_id: str, request: ClipRequest):
    """Extract a video clip between given timestamps."""
    from app.services.clips import extract_clip

    upload_dir = settings.upload_dir / job_id
    if not upload_dir.exists():
        raise HTTPException(404, "Job files not found")

    # Find the video file
    video_files = list(upload_dir.glob("*.*"))
    video_path = next((f for f in video_files if f.suffix.lower() in {".mp4", ".mkv", ".avi", ".mov", ".webm"}), None)
    if not video_path:
        raise HTTPException(404, "Video file not found")

    output_dir = settings.output_dir / job_id / "clips"
    output_dir.mkdir(parents=True, exist_ok=True)
    clip_name = f"clip_{int(request.start_time)}_{int(request.end_time)}.mp4"
    clip_path = output_dir / clip_name

    await asyncio.to_thread(
        extract_clip, video_path, request.start_time, request.end_time, clip_path, request.padding
    )

    return FileResponse(clip_path, media_type="video/mp4", filename=clip_name)


# ---------- Sharing ----------


@router.post("/jobs/{job_id}/share", response_model=ShareLinkResponse)
async def create_share_link(job_id: str, user=Depends(get_current_user)):
    """Generate a shareable link for a job result."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed":
        raise HTTPException(400, "Only completed jobs can be shared")

    share_token = row.get("share_token")
    if not share_token:
        share_token = secrets.token_urlsafe(24)
        await database.execute(
            jobs_table.update().where(jobs_table.c.id == job_id).values(share_token=share_token)
        )

    share_url = f"/shared/{share_token}"
    return ShareLinkResponse(share_url=share_url, share_token=share_token)


@router.get("/shared/{share_token}")
async def get_shared_result(share_token: str):
    """Access a shared job result via token."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.share_token == share_token)
    )
    if not row:
        raise HTTPException(404, "Shared link not found or expired")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    return json.loads(row["result_json"])


# ---------- Keyframes & Thumbnail ----------


@router.get("/jobs/{job_id}/keyframe/{scene_number}")
async def get_keyframe(job_id: str, scene_number: int):
    """Serve a keyframe image for a specific scene."""
    keyframe_path = (
        settings.output_dir / job_id / "keyframes" / f"scene_{scene_number:03d}.jpg"
    )
    if not keyframe_path.exists():
        raise HTTPException(404, "Keyframe not found")

    return FileResponse(keyframe_path, media_type="image/jpeg")


@router.get("/jobs/{job_id}/thumbnail")
async def get_thumbnail(job_id: str):
    """Serve the auto-selected thumbnail."""
    thumb_path = settings.output_dir / job_id / "thumbnail.jpg"
    if not thumb_path.exists():
        raise HTTPException(404, "Thumbnail not found")

    return FileResponse(thumb_path, media_type="image/jpeg")


# ---------- Export ----------


@router.post("/jobs/{job_id}/export")
async def export_result(job_id: str, request: ExportRequest):
    """Export analysis result in the requested format."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")
    if row["status"] != "completed" or not row["result_json"]:
        raise HTTPException(400, "Result not available")

    result = VideoResult.model_validate_json(row["result_json"])
    filename = row["original_filename"]

    if request.format == "markdown":
        content = export_markdown(result, filename)
        return PlainTextResponse(
            content, media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename={job_id}.md"},
        )
    elif request.format == "srt":
        content = export_srt(result)
        return PlainTextResponse(
            content, media_type="text/plain",
            headers={"Content-Disposition": f"attachment; filename={job_id}.srt"},
        )
    elif request.format == "json":
        content = export_json(result)
        return PlainTextResponse(
            content, media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={job_id}.json"},
        )
    elif request.format == "pdf":
        from app.services.pdf_export import export_summary_pdf

        pdf_bytes = export_summary_pdf(
            job_id=job_id,
            filename=filename,
            summary=result.summary.summary,
            chapters=[ch.model_dump() for ch in result.chapters],
            topics=result.summary.topics,
            transcript_segments=[s.model_dump() for s in result.transcript.segments],
            sentiment_summary=result.sentiment.model_dump() if result.sentiment else None,
            speakers=[s.model_dump() for s in result.speakers] if result.speakers else None,
        )
        if pdf_bytes is None:
            raise HTTPException(500, "PDF export unavailable (reportlab not installed)")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={job_id}.pdf"},
        )
    else:
        raise HTTPException(400, "Supported formats: markdown, srt, json, pdf")


# ---------- Analytics ----------


@router.get("/analytics", response_model=AnalyticsSummary)
async def get_analytics(user=Depends(require_user)):
    """Get aggregated analytics for the current user."""
    user_id = user["id"]

    total = await database.fetch_val(
        jobs_table.count().where(jobs_table.c.user_id == user_id)
    )
    completed = await database.fetch_val(
        jobs_table.count().where(
            (jobs_table.c.user_id == user_id) & (jobs_table.c.status == "completed")
        )
    )
    failed = await database.fetch_val(
        jobs_table.count().where(
            (jobs_table.c.user_id == user_id) & (jobs_table.c.status == "failed")
        )
    )

    # Total processing time from analytics events
    events = await database.fetch_all(
        analytics_table.select().where(analytics_table.c.user_id == user_id)
    )
    total_time = sum(row["processing_time_ms"] or 0 for row in events)
    avg_time = total_time / len(events) if events else 0.0

    return AnalyticsSummary(
        total_jobs=total or 0,
        completed_jobs=completed or 0,
        failed_jobs=failed or 0,
        total_processing_time_ms=total_time,
        avg_processing_time_ms=avg_time,
        jobs_by_status={
            "completed": completed or 0,
            "failed": failed or 0,
            "pending": (total or 0) - (completed or 0) - (failed or 0),
        },
    )


# ---------- Delete ----------


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str, user=Depends(get_current_user)):
    """Delete a job and its associated files."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")

    await database.execute(
        jobs_table.delete().where(jobs_table.c.id == job_id)
    )
    cleanup_job_files(job_id)
    await cache_delete(f"result:{job_id}")

    return {"message": f"Job {job_id} deleted"}


# ---------- WebSocket ----------


@router.websocket("/ws/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time progress updates."""
    await progress_manager.connect(job_id, websocket)

    try:
        row = await database.fetch_one(
            jobs_table.select().where(jobs_table.c.id == job_id)
        )
        if row:
            await websocket.send_json(
                {
                    "job_id": job_id,
                    "status": row["status"],
                    "progress": row["progress"] or 0.0,
                    "current_step": row["current_step"] or "",
                    "message": "",
                }
            )

        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await progress_manager.disconnect(job_id, websocket)


# ---------- Health ----------


health_router = APIRouter(tags=["health"])


@health_router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "version": settings.app_version}
