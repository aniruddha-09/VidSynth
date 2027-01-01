"""Tests for utility functions."""

import pytest
from pathlib import Path

from app.utils.file_utils import (
    generate_job_id,
    validate_extension,
    get_safe_filename,
)


class TestGenerateJobId:
    def test_length(self):
        job_id = generate_job_id()
        assert len(job_id) == 12

    def test_uniqueness(self):
        ids = {generate_job_id() for _ in range(100)}
        assert len(ids) == 100

    def test_is_hex(self):
        job_id = generate_job_id()
        int(job_id, 16)  # Should not raise


class TestValidateExtension:
    @pytest.mark.parametrize(
        "filename,expected",
        [
            ("video.mp4", True),
            ("video.MP4", True),
            ("file.mkv", True),
            ("clip.avi", True),
            ("movie.mov", True),
            ("stream.webm", True),
            ("file.flv", True),
            ("file.wmv", True),
            ("file.m4v", True),
            ("document.pdf", False),
            ("image.png", False),
            ("audio.mp3", False),
            ("file.exe", False),
            ("noext", False),
        ],
    )
    def test_extensions(self, filename, expected):
        assert validate_extension(filename) == expected


class TestGetSafeFilename:
    def test_preserves_extension(self):
        result = get_safe_filename("abc123", "My Video.mp4")
        assert result == "abc123.mp4"

    def test_lowercase_extension(self):
        result = get_safe_filename("abc123", "FILE.MKV")
        assert result == "abc123.mkv"

    def test_no_special_chars(self):
        result = get_safe_filename("abc123", "weird name (1).mp4")
        assert result == "abc123.mp4"
