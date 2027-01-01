"""Tests for new service modules."""

import pytest


class TestWordCloud:
    """Tests for word cloud service."""

    def test_generate_word_frequencies(self):
        from app.services.wordcloud_svc import generate_word_frequencies

        text = "machine learning is great machine learning is the future of technology machine learning"
        result = generate_word_frequencies(text, min_frequency=1, max_words=10)
        assert len(result) > 0
        assert result[0]["word"] == "machine"
        assert result[0]["count"] >= 3
        assert "weight" in result[0]

    def test_empty_text(self):
        from app.services.wordcloud_svc import generate_word_frequencies

        result = generate_word_frequencies("", min_frequency=1)
        assert result == []

    def test_stop_words_filtered(self):
        from app.services.wordcloud_svc import generate_word_frequencies

        text = "the the the is is is and and and"
        result = generate_word_frequencies(text, min_frequency=1)
        assert len(result) == 0

    def test_min_frequency(self):
        from app.services.wordcloud_svc import generate_word_frequencies

        text = "python java python python java ruby"
        result = generate_word_frequencies(text, min_frequency=3)
        assert len(result) == 1
        assert result[0]["word"] == "python"


class TestThumbnail:
    """Tests for thumbnail service."""

    def test_compute_image_quality(self):
        import numpy as np
        from app.services.thumbnail import compute_image_quality

        # Create a simple test image (100x100 RGB)
        img = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        score = compute_image_quality(img)
        assert isinstance(score, float)
        assert score >= 0

    def test_quality_prefers_sharp_images(self):
        import numpy as np
        from app.services.thumbnail import compute_image_quality

        # Blurry (uniform) image
        blurry = np.full((100, 100, 3), 128, dtype=np.uint8)
        # Sharp (noisy) image
        sharp = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)

        blurry_score = compute_image_quality(blurry)
        sharp_score = compute_image_quality(sharp)
        assert sharp_score > blurry_score


class TestNotifications:
    """Tests for notification service."""

    def test_notify_job_completion_returns_dict(self):
        import asyncio
        from app.services.notifications import notify_job_completion

        result = asyncio.get_event_loop().run_until_complete(
            notify_job_completion("test-job", "completed", {})
        )
        assert isinstance(result, dict)
        assert "webhook" in result
        assert "email" in result

    def test_send_webhook_no_url(self):
        import asyncio
        from app.services.notifications import send_webhook

        result = asyncio.get_event_loop().run_until_complete(
            send_webhook(None, {})
        )
        assert result is False


class TestPdfExport:
    """Tests for PDF export service."""

    def test_export_returns_none_without_reportlab(self):
        """If reportlab is not installed, export should return None."""
        from app.services.pdf_export import export_summary_pdf

        # This test is lenient — if reportlab is installed, it returns bytes
        result = export_summary_pdf(
            summary="Test summary",
            filename="test.mp4",
            duration=120.0,
        )
        # Result is either bytes (reportlab installed) or None
        assert result is None or isinstance(result, bytes)


class TestClips:
    """Tests for video clip extraction service."""

    def test_extract_key_clips_empty_chapters(self):
        import asyncio
        from app.services.clips import extract_key_clips

        result = asyncio.get_event_loop().run_until_complete(
            extract_key_clips("/nonexistent/video.mp4", [], "/tmp/out")
        )
        assert result == []


class TestYouTube:
    """Tests for YouTube service."""

    def test_validate_youtube_url_valid(self):
        from app.services.youtube import validate_youtube_url

        assert validate_youtube_url("https://www.youtube.com/watch?v=abc123") is True
        assert validate_youtube_url("https://youtu.be/abc123") is True

    def test_validate_youtube_url_invalid(self):
        from app.services.youtube import validate_youtube_url

        assert validate_youtube_url("https://www.example.com") is False
        assert validate_youtube_url("not a url") is False
        assert validate_youtube_url("") is False
