"""Tests for export functionality."""

import pytest

from app.models.schemas import (
    Chapter,
    SceneInfo,
    SummaryResult,
    TranscriptResult,
    TranscriptSegment,
    VideoResult,
)
from app.services.export import export_json, export_markdown, export_srt


@pytest.fixture
def sample_result():
    return VideoResult(
        transcript=TranscriptResult(
            language="en",
            segments=[
                TranscriptSegment(start=0.0, end=3.0, text="Hello everyone."),
                TranscriptSegment(start=3.0, end=6.5, text="Welcome to the video."),
                TranscriptSegment(start=6.5, end=10.0, text="Today we discuss AI."),
            ],
            full_text="Hello everyone. Welcome to the video. Today we discuss AI.",
        ),
        scenes=[
            SceneInfo(scene_number=1, start_time=0.0, end_time=5.0, duration=5.0),
            SceneInfo(scene_number=2, start_time=5.0, end_time=10.0, duration=5.0),
        ],
        chapters=[
            Chapter(
                title="Chapter 1: Introduction",
                start_time=0.0,
                end_time=5.0,
                summary="Opening remarks.",
            ),
            Chapter(
                title="Chapter 2: Main Topic",
                start_time=5.0,
                end_time=10.0,
                summary="Discussion of AI.",
            ),
        ],
        summary=SummaryResult(
            title="AI Discussion Video",
            summary="A video discussing artificial intelligence.",
            key_takeaways=["AI is transforming industries", "Machine learning is key"],
            topics=["Artificial", "Intelligence", "Machine", "Learning"],
        ),
        duration_seconds=10.0,
        word_count=11,
    )


class TestExportMarkdown:
    def test_contains_title(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "# AI Discussion Video" in md

    def test_contains_summary(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "A video discussing artificial intelligence." in md

    def test_contains_chapters(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "Chapter 1: Introduction" in md
        assert "Chapter 2: Main Topic" in md

    def test_contains_transcript(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "Hello everyone." in md
        assert "Today we discuss AI." in md

    def test_contains_stats(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "Words:" in md
        assert "Scenes:" in md

    def test_contains_takeaways(self, sample_result):
        md = export_markdown(sample_result, "test.mp4")
        assert "AI is transforming industries" in md


class TestExportSrt:
    def test_srt_format(self, sample_result):
        srt = export_srt(sample_result)
        lines = srt.strip().split("\n")

        # First subtitle block
        assert lines[0] == "1"
        assert "-->" in lines[1]
        assert "Hello everyone." in lines[2]

    def test_all_segments(self, sample_result):
        srt = export_srt(sample_result)
        assert "1\n" in srt
        assert "2\n" in srt
        assert "3\n" in srt

    def test_timestamp_format(self, sample_result):
        srt = export_srt(sample_result)
        assert "00:00:00,000 --> 00:00:03,000" in srt


class TestExportJson:
    def test_valid_json(self, sample_result):
        import json

        result = export_json(sample_result)
        data = json.loads(result)
        assert data["summary"]["title"] == "AI Discussion Video"

    def test_contains_all_fields(self, sample_result):
        import json

        data = json.loads(export_json(sample_result))
        assert "transcript" in data
        assert "scenes" in data
        assert "chapters" in data
        assert "summary" in data
        assert "duration_seconds" in data
        assert "word_count" in data
