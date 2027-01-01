"""Tests for Pydantic schemas."""

import pytest

from app.models.schemas import (
    Chapter,
    ExportRequest,
    JobStatus,
    KeyMoment,
    ProgressUpdate,
    SceneInfo,
    SummaryResult,
    TranscriptResult,
    TranscriptSegment,
    UploadResponse,
    VideoResult,
)


class TestTranscriptSegment:
    def test_create_segment(self):
        seg = TranscriptSegment(start=0.0, end=5.0, text="Hello world")
        assert seg.start == 0.0
        assert seg.end == 5.0
        assert seg.text == "Hello world"

    def test_segment_serialization(self):
        seg = TranscriptSegment(start=1.5, end=3.2, text="Test")
        data = seg.model_dump()
        assert data["start"] == 1.5
        assert data["text"] == "Test"


class TestTranscriptResult:
    def test_create_transcript(self):
        segments = [
            TranscriptSegment(start=0, end=2, text="First"),
            TranscriptSegment(start=2, end=4, text="Second"),
        ]
        result = TranscriptResult(
            language="en", segments=segments, full_text="First Second"
        )
        assert result.language == "en"
        assert len(result.segments) == 2
        assert result.full_text == "First Second"

    def test_empty_transcript(self):
        result = TranscriptResult(language="en", segments=[], full_text="")
        assert len(result.segments) == 0


class TestSceneInfo:
    def test_scene_with_keyframe(self):
        scene = SceneInfo(
            scene_number=1,
            start_time=0.0,
            end_time=10.5,
            duration=10.5,
            keyframe_path="/tmp/scene_001.jpg",
        )
        assert scene.scene_number == 1
        assert scene.keyframe_path == "/tmp/scene_001.jpg"

    def test_scene_without_keyframe(self):
        scene = SceneInfo(
            scene_number=2, start_time=10.5, end_time=20.0, duration=9.5
        )
        assert scene.keyframe_path is None


class TestChapter:
    def test_create_chapter(self):
        ch = Chapter(
            title="Introduction",
            start_time=0.0,
            end_time=60.0,
            summary="Overview of the topic.",
        )
        assert ch.title == "Introduction"
        assert ch.end_time == 60.0


class TestKeyMoment:
    def test_valid_score(self):
        km = KeyMoment(timestamp=30.0, description="Key point", importance_score=0.8)
        assert km.importance_score == 0.8

    def test_boundary_scores(self):
        km_low = KeyMoment(timestamp=0, description="Low", importance_score=0.0)
        km_high = KeyMoment(timestamp=0, description="High", importance_score=1.0)
        assert km_low.importance_score == 0.0
        assert km_high.importance_score == 1.0

    def test_invalid_score(self):
        with pytest.raises(Exception):
            KeyMoment(timestamp=0, description="Bad", importance_score=1.5)


class TestSummaryResult:
    def test_full_summary(self):
        summary = SummaryResult(
            title="Test Video",
            summary="A summary of the video.",
            key_takeaways=["Point 1", "Point 2"],
            topics=["AI", "ML"],
            key_moments=[
                KeyMoment(timestamp=10.0, description="Intro", importance_score=0.9)
            ],
        )
        assert len(summary.key_takeaways) == 2
        assert len(summary.topics) == 2


class TestVideoResult:
    def test_complete_result(self):
        result = VideoResult(
            transcript=TranscriptResult(
                language="en",
                segments=[TranscriptSegment(start=0, end=1, text="Hi")],
                full_text="Hi",
            ),
            scenes=[
                SceneInfo(scene_number=1, start_time=0, end_time=5, duration=5)
            ],
            chapters=[
                Chapter(title="Ch 1", start_time=0, end_time=5, summary="Intro")
            ],
            summary=SummaryResult(
                title="T",
                summary="S",
                key_takeaways=[],
                topics=[],
            ),
            duration_seconds=5.0,
            word_count=1,
        )
        assert result.word_count == 1
        assert result.duration_seconds == 5.0


class TestJobStatus:
    def test_valid_progress(self):
        from datetime import datetime

        job = JobStatus(
            id="abc123",
            filename="test.mp4",
            status="processing",
            progress=50.0,
            created_at=datetime.now(),
        )
        assert job.progress == 50.0

    def test_progress_bounds(self):
        from datetime import datetime

        with pytest.raises(Exception):
            JobStatus(
                id="x",
                filename="t.mp4",
                status="x",
                progress=150.0,
                created_at=datetime.now(),
            )


class TestExportRequest:
    def test_markdown_format(self):
        req = ExportRequest(format="markdown")
        assert req.format == "markdown"


class TestUploadResponse:
    def test_upload_response(self):
        resp = UploadResponse(id="abc", message="Uploaded", filename="v.mp4")
        assert resp.id == "abc"


class TestProgressUpdate:
    def test_progress_update(self):
        update = ProgressUpdate(
            job_id="abc",
            status="processing",
            progress=45.0,
            current_step="Transcribing",
        )
        assert update.current_step == "Transcribing"
