"""YouTube client, mocked — no Google credentials, no network.

Real backend contract (backend/app/services/youtube_service.py):
- MockYouTubeClient().upload_video(file_path, title, description, tags,
  privacy) -> {"id": "mock-video-123", ...}
- MockYouTubeClient().get_video_stats(video_id) -> zeroed stats dict.
- get_youtube_client(use_mock=True) / (no token) -> MockYouTubeClient.
- RealYouTubeClient requires GOOGLE_CLIENT_ID and raises without a token.
"""
import pytest

from backend.app.services.youtube_service import (
    MockYouTubeClient, RealYouTubeClient, YouTubeClient, get_youtube_client)


def test_mock_upload_returns_video_id():
    result = MockYouTubeClient().upload_video(
        "/tmp/fake.mp4", "Test title", "desc", ["a", "b"], privacy="private")
    assert result["id"] == "mock-video-123"
    assert result["privacy"] == "private"
    assert result["title"] == "Test title"


def test_mock_stats_are_zeroed():
    stats = MockYouTubeClient().get_video_stats("mock-video-123")
    assert stats["video_id"] == "mock-video-123"
    assert stats["views"] == 0 and stats["likes"] == 0


def test_get_client_without_token_returns_mock():
    assert isinstance(get_youtube_client(access_token=""), MockYouTubeClient)
    assert isinstance(get_youtube_client(use_mock=True), MockYouTubeClient)


def test_base_client_without_token_raises():
    with pytest.raises(RuntimeError, match="not connected"):
        YouTubeClient(access_token="").upload_video(
            "/tmp/f.mp4", "t", "d", [])


def test_real_client_requires_google_config():
    with pytest.raises(RuntimeError):
        RealYouTubeClient(access_token="fake-token-not-real")
