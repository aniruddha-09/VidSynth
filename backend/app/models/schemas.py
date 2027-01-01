"""Pydantic models for API request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---


class UserRegister(BaseModel):
    """User registration request."""

    email: str = Field(description="User email")
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """User login request."""

    email: str
    password: str


class TokenResponse(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str


class UserProfile(BaseModel):
    """User info response."""

    id: int
    email: str
    username: str
    is_active: bool
    created_at: datetime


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


# --- Speaker Diarization ---


class SpeakerSegment(BaseModel):
    """A speaker turn in the diarization output."""

    start: float
    end: float
    speaker: str


# --- Sentiment ---


class SegmentSentiment(BaseModel):
    """Sentiment for a single transcript segment."""

    start: float
    end: float
    text: str
    label: str  # positive, negative, neutral
    score: float


class SentimentSummary(BaseModel):
    """Overall sentiment analysis."""

    overall: str
    distribution: dict[str, float]
    trend: list[dict]
    segments: list[SegmentSentiment]


# --- Semantic Search ---


class SearchRequest(BaseModel):
    """Semantic search query."""

    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=50)


class SearchResult(BaseModel):
    """A single search result."""

    text: str
    start: float
    end: float
    score: float


class SearchResponse(BaseModel):
    """Semantic search results."""

    query: str
    results: list[SearchResult]


# --- Word Cloud ---


class WordFrequency(BaseModel):
    """Word with frequency data."""

    word: str
    count: int
    weight: float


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
    speakers: list[SpeakerSegment] | None = None
    sentiment: SentimentSummary | None = None
    thumbnail_path: str | None = None
    word_cloud: list[WordFrequency] | None = None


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
    source_url: str | None = None
    share_token: str | None = None
    batch_id: str | None = None


class JobListResponse(BaseModel):
    """List of all jobs."""

    jobs: list[JobStatus]
    total: int


class UploadResponse(BaseModel):
    """Response after uploading a video."""

    id: str
    message: str
    filename: str


# --- YouTube Ingest ---


class YouTubeRequest(BaseModel):
    """YouTube URL submission."""

    url: str = Field(description="YouTube video URL")
    custom_prompt: str | None = Field(default=None, max_length=1000)
    webhook_url: str | None = None
    notification_email: str | None = None


# --- Batch ---


class BatchSubmitResponse(BaseModel):
    """Batch job submission result."""

    batch_id: str
    job_ids: list[str]
    total: int


# --- Sharing ---


class ShareLinkResponse(BaseModel):
    """Shareable link for a job result."""

    share_url: str
    share_token: str


# --- Analytics ---


class AnalyticsEvent(BaseModel):
    """An analytics event."""

    event_type: str
    event_data: dict | None = None


class AnalyticsSummary(BaseModel):
    """Aggregated analytics data."""

    total_jobs: int
    completed_jobs: int
    failed_jobs: int
    total_processing_time_ms: int
    avg_processing_time_ms: float
    jobs_by_status: dict[str, int]


# --- Clip Extraction ---


class ClipRequest(BaseModel):
    """Request to extract a video clip."""

    start_time: float = Field(ge=0.0)
    end_time: float = Field(ge=0.0)
    padding: float = Field(default=2.0, ge=0.0, le=10.0)


class ClipInfo(BaseModel):
    """Extracted clip metadata."""

    chapter: str
    path: str
    start: float
    end: float


# --- Custom Prompt ---


class CustomPromptRequest(BaseModel):
    """Custom prompt for re-summarization."""

    prompt: str = Field(min_length=5, max_length=2000)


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

    format: str = Field(description="Export format: markdown, json, srt, pdf")
