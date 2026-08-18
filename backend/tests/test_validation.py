import pytest

from app.utils.validation import (
    detect_supported_platform,
    is_valid_instagram_reel_url,
    is_valid_youtube_video_url,
)


@pytest.mark.parametrize("url", [
    "https://www.instagram.com/reel/ABC123/",
    "https://instagram.com/reels/ABC123?utm_source=test",
    "https://m.instagram.com/p/ABC123/",
])
def test_accepts_supported_instagram_urls(url: str) -> None:
    assert is_valid_instagram_reel_url(url)


@pytest.mark.parametrize("url", [
    "https://example.com/reel/ABC123/",
    "https://instagram.com/accounts/login/",
    "javascript:alert(1)",
    "https://instagram.com.evil.example/reel/ABC123/",
    "https://user:pass@instagram.com/reel/ABC123/",
])
def test_rejects_invalid_urls(url: str) -> None:
    assert not is_valid_instagram_reel_url(url)


@pytest.mark.parametrize("url", [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ?t=4",
    "https://m.youtube.com/shorts/dQw4w9WgXcQ",
    "https://youtube.com/live/dQw4w9WgXcQ",
])
def test_accepts_supported_youtube_urls(url: str) -> None:
    assert is_valid_youtube_video_url(url)
    assert detect_supported_platform(url) == "youtube"


@pytest.mark.parametrize("url", [
    "https://youtube.example/watch?v=dQw4w9WgXcQ",
    "https://youtube.com/playlist?list=PL123456",
    "https://youtube.com/watch?list=PL123456",
    "https://youtube.com/watch?v=bad!id",
    "https://user:pass@youtube.com/watch?v=dQw4w9WgXcQ",
])
def test_rejects_invalid_youtube_urls(url: str) -> None:
    assert not is_valid_youtube_video_url(url)
    assert detect_supported_platform(url) is None
