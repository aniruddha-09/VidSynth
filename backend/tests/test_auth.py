"""Tests for authentication module."""

import pytest
from unittest.mock import patch, MagicMock
from app.core.auth import hash_password, verify_password, create_access_token


def test_hash_password():
    """Hashed password should not match plaintext."""
    hashed = hash_password("testpass123")
    assert hashed != "testpass123"
    assert hashed.startswith("$2b$")


def test_verify_password():
    """Verification should succeed for correct password."""
    hashed = hash_password("mypassword")
    assert verify_password("mypassword", hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_create_access_token():
    """Token should be a non-empty string."""
    token = create_access_token({"sub": "test@example.com"})
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_access_token_with_expiry():
    """Token with custom expiry should still be valid."""
    from datetime import timedelta
    token = create_access_token({"sub": "user@test.com"}, expires_delta=timedelta(hours=1))
    assert isinstance(token, str)
    assert len(token) > 20
