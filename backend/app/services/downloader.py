import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yt_dlp

from app.config import Settings
from app.utils.validation import Platform

logger = logging.getLogger(__name__)
DownloadFormat = Literal["mp4", "mp3"]


class DownloadError(Exception):
    """A safe, user-facing download failure."""


@dataclass(frozen=True)
class DownloadedFile:
    path: Path
    filename: str
    media_type: str


def _download_sync(
    url: str,
    output_format: DownloadFormat,
    directory: Path,
    settings: Settings,
    platform: Platform,
) -> DownloadedFile:
    output_template = str(directory / "source.%(ext)s")
    options: dict[str, object] = {
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 20,
        "retries": 2,
        "fragment_retries": 2,
        "max_filesize": settings.max_download_size_mb * 1024 * 1024,
        "restrictfilenames": True,
        # YouTube requires a supported JS runtime plus yt-dlp-ejs to solve
        # current player challenges. Node 22+ is an explicit prerequisite.
        "js_runtimes": {"node": {}},
    }
    if platform == "youtube":
        # YouTube's anonymous adaptive formats currently require PO tokens.
        # Its web client exposes a progressive MP4 that works without user
        # credentials and can also serve as the source for MP3 extraction.
        options["extractor_args"] = {"youtube": {"player_client": ["web_embedded"]}}
        youtube_progressive = "best[ext=mp4][vcodec!=none][acodec!=none]/best"
    if output_format == "mp4":
        options.update({
            "format": youtube_progressive if platform == "youtube" else "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]",
            "merge_output_format": "mp4",
        })
        final_path = directory / "video.mp4"
    else:
        options.update({
            "format": youtube_progressive if platform == "youtube" else "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
        final_path = directory / "audio.mp3"

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            prepared = Path(ydl.prepare_filename(info))
    except yt_dlp.utils.DownloadError as exc:
        message = str(exc).lower()
        if "ffmpeg not found" in message or "ffprobe and ffmpeg not found" in message:
            raise DownloadError("FFmpeg is not installed or is not available on the server PATH.") from exc
        if "http error 403" in message or "forbidden" in message:
            raise DownloadError("The video host refused the media request. Please retry with an updated downloader.") from exc
        if "private" in message or "login" in message or "not available" in message:
            raise DownloadError("This video is private, restricted, or unavailable.") from exc
        raise DownloadError("Unable to download this video. It may be unavailable or unsupported.") from exc
    except Exception as exc:
        logger.exception("Unexpected downloader failure")
        raise DownloadError("The download service could not process this video.") from exc

    if output_format == "mp4":
        produced = prepared.with_suffix(".mp4")
    else:
        produced = prepared.with_suffix(".mp3")
    if not produced.is_file():
        candidates = list(directory.glob(f"*.{output_format}"))
        if not candidates:
            raise DownloadError("The requested media file could not be created.")
        produced = candidates[0]
    produced.replace(final_path)
    return DownloadedFile(
        path=final_path,
        filename=final_path.name,
        media_type="video/mp4" if output_format == "mp4" else "audio/mpeg",
    )


async def download_media(
    url: str,
    output_format: DownloadFormat,
    directory: Path,
    settings: Settings,
    platform: Platform,
) -> DownloadedFile:
    logger.info("Download started")
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(_download_sync, url, output_format, directory, settings, platform),
            timeout=settings.download_timeout_seconds,
        )
    except TimeoutError as exc:
        raise DownloadError("The download timed out. Please try again later.") from exc
    logger.info("Download completed")
    return result
