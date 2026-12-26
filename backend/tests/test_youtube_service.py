"""Offline unit tests for YouTubeService."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from youtube_transcript_api import TranscriptsDisabled

from backend.app.schemas import VideoItem
from backend.app.services.youtube_service import YouTubeService


def test_parse_url_variants():
    assert YouTubeService.parse_url("https://www.youtube.com/watch?v=abc123") == ("abc123", None)
    assert YouTubeService.parse_url("https://www.youtube.com/playlist?list=PL999") == (None, "PL999")
    assert YouTubeService.parse_url("https://www.youtube.com/watch?v=abc123&list=PL999") == ("abc123", "PL999")
    assert YouTubeService.parse_url("https://youtu.be/xyz789?list=PL111") == ("xyz789", "PL111")
    assert YouTubeService.parse_url("https://example.com/video") == (None, None)


def test_is_likely_non_educational():
    music_cat = VideoItem(
        video_id="v1",
        title="Random Clip",
        url="https://www.youtube.com/watch?v=v1",
        category="Music",
    )
    flagged, reason = YouTubeService.is_likely_non_educational(music_cat)
    assert flagged is True
    assert "Music" in reason

    music_label = VideoItem(
        video_id="v2",
        title="Track One",
        url="https://www.youtube.com/watch?v=v2",
        channel="T-Series",
    )
    flagged, reason = YouTubeService.is_likely_non_educational(music_label)
    assert flagged is True
    assert "T-Series" in reason

    music_title = VideoItem(
        video_id="v3",
        title="Demo (Official Music Video)",
        url="https://www.youtube.com/watch?v=v3",
        channel="Indie Creator",
    )
    flagged, reason = YouTubeService.is_likely_non_educational(music_title)
    assert flagged is True
    assert "music" in reason.lower()

    lecture = VideoItem(
        video_id="v4",
        title="Consistent Hashing Explained",
        url="https://www.youtube.com/watch?v=v4",
        channel="System Design Lab",
        category="Education",
    )
    assert YouTubeService.is_likely_non_educational(lecture) == (False, None)


def test_clean_transcript_text():
    raw = "[Music] Hello   hello world (applause) this is is   a test [Laughter]"
    cleaned = YouTubeService.clean_transcript_text(raw)
    assert cleaned == "Hello world this is a test"
    assert YouTubeService.clean_transcript_text("[Music] (cheering)") == ""


def test_fetch_oembed_metadata_success():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "title": "ReAct Agents Intro",
        "author_name": "AI Course",
        "thumbnail_url": "https://i.ytimg.com/vi/vid123/hqdefault.jpg",
    }

    with patch("backend.app.services.youtube_service.requests.get", return_value=mock_resp) as mock_get:
        video = YouTubeService.fetch_oembed_metadata("vid123")

    assert video is not None
    assert video.video_id == "vid123"
    assert video.title == "ReAct Agents Intro"
    assert video.channel == "AI Course"
    assert video.url == "https://www.youtube.com/watch?v=vid123"
    mock_get.assert_called_once()


def test_fetch_oembed_metadata_failure_returns_none():
    with patch("backend.app.services.youtube_service.requests.get", side_effect=RuntimeError("network down")):
        assert YouTubeService.fetch_oembed_metadata("vid123") is None


def test_fetch_transcript_success_with_object_and_dict_snippets():
    mock_transcript = MagicMock()
    mock_transcript.language_code = "en-US"
    mock_transcript.fetch.return_value = [
        SimpleNamespace(text="[Music] Hello world"),
        {"text": "world of Python Python"},
    ]

    mock_list = MagicMock()
    mock_list.find_transcript.return_value = mock_transcript

    mock_api = MagicMock()
    mock_api.list.return_value = mock_list

    with patch("backend.app.services.youtube_service.YouTubeTranscriptApi", return_value=mock_api):
        result = YouTubeService.fetch_transcript("vid123", "Sample Title")

    assert result.available is True
    assert result.language == "en-US"
    assert result.cleaned_text == "Hello world of Python"
    assert result.word_count == 4
    assert result.fallback_reason is None


def test_fetch_transcript_disabled_returns_fallback():
    mock_api = MagicMock()
    mock_api.list.side_effect = TranscriptsDisabled("vid123")
    mock_cls = MagicMock(return_value=mock_api)
    del mock_cls.list_transcripts

    with patch("backend.app.services.youtube_service.YouTubeTranscriptApi", mock_cls):
        result = YouTubeService.fetch_transcript("vid123", "Disabled Captions")

    assert result.available is False
    assert "disabled" in result.fallback_reason.lower()
