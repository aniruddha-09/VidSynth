"""API route definitions."""

import asyncio
import json
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse, PlainTextResponse

from app.core.config import settings
from app.core.database import database, jobs_table
from app.models.schemas import (
    ExportRequest,
    JobListResponse,
    JobStatus,
    UploadResponse,
    VideoResult,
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

router = APIRouter(prefix="/api/v1", tags=["video"])


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile,
    background_tasks: BackgroundTasks,
):
    """Upload a video file and start processing.

    Accepts video files up to the configured max size.
    Returns a job ID for tracking progress.
    """
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    if not validate_extension(file.filename):
        raise HTTPException(
            400,
            f"Unsupported format. Allowed: mp4, mkv, avi, mov, webm, flv, wmv, m4v",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    if file_size > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            413, f"File too large. Max: {settings.max_upload_size_mb} MB"
        )

    # Create job
    job_id = generate_job_id()
    safe_name = get_safe_filename(job_id, file.filename)

    # Save file
    upload_dir = settings.upload_dir / job_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    video_path = upload_dir / safe_name

    with open(video_path, "wb") as f:
        f.write(content)

    # Insert job record
    await database.execute(
        jobs_table.insert().values(
            id=job_id,
            filename=safe_name,
            original_filename=file.filename,
            file_size=file_size,
            status="pending",
            progress=0.0,
        )
    )

    # Start processing in background
    background_tasks.add_task(process_video, job_id, video_path)

    logger.info("Job %s created for %s (%d bytes)", job_id, file.filename, file_size)

    return UploadResponse(
        id=job_id,
        message="Video uploaded. Processing started.",
        filename=file.filename,
    )


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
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
    )


@router.get("/jobs/{job_id}/result")
async def get_result(job_id: str):
    """Get the full analysis result for a completed job."""
    row = await database.fetch_one(
        jobs_table.select().where(jobs_table.c.id == job_id)
    )
    if not row:
        raise HTTPException(404, "Job not found")

    if row["status"] != "completed":
        raise HTTPException(400, f"Job is {row['status']}, not completed")

    if not row["result_json"]:
        raise HTTPException(500, "Result data missing")

    return json.loads(row["result_json"])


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


@router.get("/jobs/{job_id}/keyframe/{scene_number}")
async def get_keyframe(job_id: str, scene_number: int):
    """Serve a keyframe image for a specific scene."""
    keyframe_path = (
        settings.output_dir / job_id / "keyframes" / f"scene_{scene_number:03d}.jpg"
    )
    if not keyframe_path.exists():
        raise HTTPException(404, "Keyframe not found")

    return FileResponse(keyframe_path, media_type="image/jpeg")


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
    else:
        raise HTTPException(400, "Supported formats: markdown, srt, json")


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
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

    return {"message": f"Job {job_id} deleted"}


@router.websocket("/ws/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time progress updates."""
    await progress_manager.connect(job_id, websocket)

    try:
        # Send current status immediately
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

        # Keep connection alive
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await progress_manager.disconnect(job_id, websocket)


# Health check
health_router = APIRouter(tags=["health"])


@health_router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "version": settings.app_version}
