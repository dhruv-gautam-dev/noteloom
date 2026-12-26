"""Offline unit tests for GeminiService."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from pydantic import BaseModel

from backend.app.services.gemini_service import GeminiService


class SampleOutput(BaseModel):
    topic: str
    score: int


def test_is_transient_error():
    assert GeminiService.is_transient_error("503 UNAVAILABLE") is True
    assert GeminiService.is_transient_error("429 resource_exhausted") is True
    assert GeminiService.is_transient_error("504 GATEWAY_TIMEOUT") is True
    assert GeminiService.is_transient_error("DEADLINE_EXCEEDED") is True
    assert GeminiService.is_transient_error("400 INVALID_ARGUMENT") is False
    assert GeminiService.is_transient_error("Schema validation failed") is False


def test_generate_structured_returns_parsed_response():
    expected = SampleOutput(topic="Caching", score=9)
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(parsed=expected, text=None)

    with patch.object(GeminiService, "get_client", return_value=mock_client):
        result = GeminiService.generate_structured(
            model="gemini-2.5-flash",
            prompt="Explain caching",
            response_schema=SampleOutput,
            system_instruction="Be concise.",
            temperature=0.1,
        )

    assert result == expected
    mock_client.models.generate_content.assert_called_once()


def test_generate_structured_falls_back_to_json_text():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        parsed=None,
        text='{"topic": "Sharding", "score": 8}',
    )

    with patch.object(GeminiService, "get_client", return_value=mock_client):
        result = GeminiService.generate_structured(
            model="gemini-2.5-flash",
            prompt="Explain sharding",
            response_schema=SampleOutput,
        )

    assert result == SampleOutput(topic="Sharding", score=8)


def test_generate_structured_retries_transient_error_then_succeeds():
    expected = SampleOutput(topic="Retries", score=10)
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [
        RuntimeError("429 RESOURCE_EXHAUSTED"),
        SimpleNamespace(parsed=expected, text=None),
    ]

    with (
        patch.object(GeminiService, "get_client", return_value=mock_client),
        patch("backend.app.services.gemini_service.time.sleep") as mock_sleep,
    ):
        result = GeminiService.generate_structured(
            model="gemini-2.5-flash",
            prompt="Explain retries",
            response_schema=SampleOutput,
        )

    assert result == expected
    assert mock_client.models.generate_content.call_count == 2
    mock_sleep.assert_called_once_with(2)


def test_generate_structured_raises_non_transient_error_immediately():
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = ValueError("400 INVALID_ARGUMENT")

    with (
        patch.object(GeminiService, "get_client", return_value=mock_client),
        patch("backend.app.services.gemini_service.time.sleep") as mock_sleep,
        pytest.raises(ValueError, match="400 INVALID_ARGUMENT"),
    ):
        GeminiService.generate_structured(
            model="gemini-2.5-flash",
            prompt="Bad prompt",
            response_schema=SampleOutput,
        )

    assert mock_client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()
