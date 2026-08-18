import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models.schemas import HealthResponse
from app.routes.download import router as download_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
settings = get_settings()
app = FastAPI(title="Instagram and YouTube Media Downloader API", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_origin_regex=settings.allowed_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(download_router)


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
async def health() -> HealthResponse:
    return HealthResponse()


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    format_error = any(error.get("loc", [])[-1:] == ("format",) for error in exc.errors())
    message = "Unsupported format. Use mp4 or mp3." if format_error else "Invalid request."
    return JSONResponse(status_code=422, content={"error": message})


def find_frontend_dist() -> Path | None:
    backend_directory = Path(__file__).resolve().parents[1]
    candidates = (
        backend_directory / "frontend" / "dist",  # Combined Docker image
        backend_directory.parent / "frontend" / "dist",  # Local repository
    )
    return next((path for path in candidates if (path / "index.html").is_file()), None)


frontend_dist = find_frontend_dist()
if frontend_dist is not None:
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
