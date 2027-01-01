"""Tests for configuration."""

from app.core.config import Settings


class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.app_name == "VidSynth"
        assert s.app_version == "1.0.0"
        assert s.whisper_model == "base"
        assert s.max_upload_size_mb == 500
        assert s.max_concurrent_jobs == 3

    def test_cors_origins(self):
        s = Settings()
        assert "http://localhost:5173" in s.cors_origins

    def test_scene_threshold(self):
        s = Settings()
        assert s.scene_threshold == 27.0
        assert s.min_scene_length_seconds == 2.0

    def test_summarizer_defaults(self):
        s = Settings()
        assert "bart" in s.summarizer_model.lower()
        assert s.max_summary_length > s.min_summary_length

    def test_setup_dirs(self, tmp_path):
        s = Settings(upload_dir=tmp_path / "up", output_dir=tmp_path / "out")
        s.setup_dirs()
        assert (tmp_path / "up").exists()
        assert (tmp_path / "out").exists()
