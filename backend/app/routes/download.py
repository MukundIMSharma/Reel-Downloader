import asyncio
import logging
import tempfile
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.models.schemas import DownloadRequest
from app.services.downloader import DownloadError, download_media
from app.utils.cleanup import remove_temporary_directory
from app.utils.validation import detect_supported_platform

router = APIRouter(prefix="/api", tags=["downloads"])
logger = logging.getLogger(__name__)
_semaphores: dict[int, asyncio.Semaphore] = {}
_request_times: defaultdict[str, deque[float]] = defaultdict(deque)
_rate_lock = asyncio.Lock()


def _semaphore(limit: int) -> asyncio.Semaphore:
    return _semaphores.setdefault(limit, asyncio.Semaphore(limit))


async def _check_rate_limit(client: str, settings: Settings) -> None:
    now = time.monotonic()
    async with _rate_lock:
        entries = _request_times[client]
        while entries and entries[0] <= now - settings.rate_limit_window_seconds:
            entries.popleft()
        if len(entries) >= settings.rate_limit_requests:
            raise HTTPException(status_code=429, detail="Too many requests. Please try again shortly.")
        entries.append(now)


@router.post("/download", response_class=FileResponse)
async def create_download(
    payload: DownloadRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    logger.info("Request received")
    client = request.client.host if request.client else "unknown"
    await _check_rate_limit(client, settings)
    platform = detect_supported_platform(payload.url)
    if platform is None:
        raise HTTPException(status_code=400, detail="Invalid Instagram or YouTube video URL")
    logger.info("URL validated for platform=%s", platform)

    semaphore = _semaphore(settings.max_concurrent_downloads)
    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=5)
    except TimeoutError as exc:
        raise HTTPException(status_code=503, detail="The server is busy. Please try again shortly.") from exc

    temp_path = Path(tempfile.mkdtemp(prefix="media-download-"))
    try:
        result = await download_media(payload.url, payload.format, temp_path, settings, platform)
    except DownloadError as exc:
        remove_temporary_directory(temp_path)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception:
        remove_temporary_directory(temp_path)
        logger.exception("Unexpected request failure")
        raise HTTPException(status_code=500, detail="An unexpected server error occurred.")
    finally:
        semaphore.release()

    background_tasks.add_task(remove_temporary_directory, temp_path)
    logger.info("File returned")
    return FileResponse(
        path=result.path,
        media_type=result.media_type,
        filename=result.filename,
        background=background_tasks,
    )
