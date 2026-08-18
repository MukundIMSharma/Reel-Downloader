from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.downloader import DownloadError, DownloadedFile

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_local_development_cors_preflight() -> None:
    response = client.options(
        "/api/download",
        headers={
            "Origin": "http://127.0.0.1:5174",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5174"


def test_unknown_origin_is_not_allowed() -> None:
    response = client.get("/api/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in response.headers


def test_invalid_instagram_url() -> None:
    response = client.post("/api/download", json={"url": "https://example.com/video", "format": "mp4"})
    assert response.status_code == 400
    assert response.json() == {"error": "Invalid Instagram or YouTube video URL"}


def test_invalid_format() -> None:
    response = client.post("/api/download", json={"url": "https://instagram.com/reel/abc123/", "format": "wav"})
    assert response.status_code == 422
    assert response.json() == {"error": "Unsupported format. Use mp4 or mp3."}


@patch("app.routes.download.download_media", new_callable=AsyncMock)
def test_download_error_is_safe(mock_download: AsyncMock) -> None:
    mock_download.side_effect = DownloadError("This video is private, restricted, or unavailable.")
    response = client.post("/api/download", json={"url": "https://instagram.com/reel/abc123/", "format": "mp4"})
    assert response.status_code == 422
    assert "private" in response.json()["error"]


@patch("app.routes.download.download_media", new_callable=AsyncMock)
def test_successful_file_download(mock_download: AsyncMock) -> None:
    fixture_directory = Path(__file__).parent / "fixtures"
    media = fixture_directory / "video.mp4"
    mock_download.return_value = DownloadedFile(media, "video.mp4", "video/mp4")
    with (
        patch("app.routes.download.tempfile.mkdtemp", return_value=str(fixture_directory)),
        patch("app.routes.download.remove_temporary_directory"),
    ):
        response = client.post("/api/download", json={"url": "https://instagram.com/reel/abc123/", "format": "mp4"})
    assert response.status_code == 200
    assert response.content.startswith(b"test-media")
    assert "video.mp4" in response.headers["content-disposition"]


@patch("app.routes.download.download_media", new_callable=AsyncMock)
def test_youtube_url_reaches_downloader(mock_download: AsyncMock) -> None:
    mock_download.side_effect = DownloadError("Expected mocked failure")
    response = client.post(
        "/api/download",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "format": "mp3"},
    )
    assert response.status_code == 422
    assert response.json() == {"error": "Expected mocked failure"}
    mock_download.assert_awaited_once()
