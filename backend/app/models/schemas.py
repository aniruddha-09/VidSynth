"""Pydantic models for API request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


# --- Transcript ---


class TranscriptSegment(BaseModel):
    """A single segment of the transcript with timestamps."""

    start: float = Field(description="Start time in seconds")
    end: float = Field(description="End time in seconds")
    text: str = Field(description="Transcribed text")


class TranscriptResult(BaseModel):
    """Full transcript with segments."""

    language: str = Field(description="Detected language")
    segments: list[TranscriptSegment]
    full_text: str = Field(description="Concatenated full transcript")


# --- Scene Detection ---


class SceneInfo(BaseModel):
    """Detected scene boundary."""

    scene_number: int
    start_time: float
    end_time: float
    duration: float
    keyframe_path: str | None = None


# --- Chapters ---


class Chapter(BaseModel):
    """An auto-generated chapter."""

    title: str
    start_time: float
    end_time: float
    summary: str


# --- Key Moments ---


class KeyMoment(BaseModel):
    """A notable moment in the video."""

    timestamp: float
    description: str
    importance_score: float = Field(ge=0.0, le=1.0)


# --- Summary ---


class SummaryResult(BaseModel):
    """AI-generated summary of the video."""

    title: str = Field(description="Auto-generated title")
    summary: str = Field(description="Concise summary")
    key_takeaways: list[str] = Field(description="Bullet-point takeaways")
    topics: list[str] = Field(description="Main topics discussed")
    key_moments: list[KeyMoment] = Field(default_factory=list)


# --- Full Result ---


class VideoResult(BaseModel):
    """Complete analysis result for a video."""

    transcript: TranscriptResult
    scenes: list[SceneInfo]
    chapters: list[Chapter]
    summary: SummaryResult
    duration_seconds: float
    word_count: int


# --- Job ---


class JobStatus(BaseModel):
    """Current status of a processing job."""

    id: str
    filename: str
    status: str  # pending, processing, completed, failed
    progress: float = Field(ge=0.0, le=100.0)
    current_step: str | None = None
    error_message: str | None = None
    created_at: datetime
    duration_seconds: float | None = None


class JobListResponse(BaseModel):
    """List of all jobs."""

    jobs: list[JobStatus]
    total: int


class UploadResponse(BaseModel):
    """Response after uploading a video."""

    id: str
    message: str
    filename: str


# --- WebSocket ---


class ProgressUpdate(BaseModel):
    """Real-time progress update sent via WebSocket."""

    job_id: str
    status: str
    progress: float
    current_step: str
    message: str | None = None


# --- Export ---


class ExportRequest(BaseModel):
    """Export format options."""

    format: str = Field(description="Export format: markdown, json, srt")
