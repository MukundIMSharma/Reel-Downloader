import re
from typing import Literal
from urllib.parse import parse_qs, urlparse


Platform = Literal["instagram", "youtube"]
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}
INSTAGRAM_PATHS = {"reel", "reels", "p", "tv"}
YOUTUBE_PATHS = {"shorts", "live", "embed"}
MEDIA_ID = re.compile(r"^[A-Za-z0-9_-]{6,64}$")


def _safe_url(value: str):
    try:
        parsed = urlparse(value)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"}:
        return None
    if parsed.username or parsed.password or parsed.port:
        return None
    return parsed


def is_valid_instagram_reel_url(value: str) -> bool:
    parsed = _safe_url(value)
    if parsed is None or parsed.hostname not in INSTAGRAM_HOSTS:
        return False
    parts = [part for part in parsed.path.split("/") if part]
    return len(parts) == 2 and parts[0] in INSTAGRAM_PATHS and bool(MEDIA_ID.fullmatch(parts[1]))


def is_valid_youtube_video_url(value: str) -> bool:
    parsed = _safe_url(value)
    if parsed is None or parsed.hostname not in YOUTUBE_HOSTS:
        return False
    parts = [part for part in parsed.path.split("/") if part]
    if parsed.hostname == "youtu.be":
        return len(parts) == 1 and bool(MEDIA_ID.fullmatch(parts[0]))
    if parsed.path.rstrip("/") == "/watch":
        video_ids = parse_qs(parsed.query).get("v", [])
        return len(video_ids) == 1 and bool(MEDIA_ID.fullmatch(video_ids[0]))
    return len(parts) == 2 and parts[0] in YOUTUBE_PATHS and bool(MEDIA_ID.fullmatch(parts[1]))


def detect_supported_platform(value: str) -> Platform | None:
    if is_valid_instagram_reel_url(value):
        return "instagram"
    if is_valid_youtube_video_url(value):
        return "youtube"
    return None
