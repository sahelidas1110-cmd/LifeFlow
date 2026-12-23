"""Unit tests for the OpenAI API client."""

from unittest.mock import MagicMock

import pytest

from lifeflow.backend.integrations.openai import client as openai_client


def test_get_openai_client(monkeypatch):
    """Test creating an authenticated OpenAI client."""

    monkeypatch.setattr(
        openai_client.settings,
        "openai_api_key",
        "test-api-key",
    )

    mock_client = MagicMock()

    monkeypatch.setattr(
        openai_client,
        "OpenAI",
        lambda api_key: mock_client,
    )

    result = openai_client.get_openai_client()

    assert result is mock_client


def test_get_openai_client_without_api_key(monkeypatch):
    """Test that client creation fails when the API key is missing."""

    monkeypatch.setattr(
        openai_client.settings,
        "openai_api_key",
        "",
    )

    with pytest.raises(
        ValueError,
        match="OPENAI_API_KEY is not configured.",
    ):
        openai_client.get_openai_client()
