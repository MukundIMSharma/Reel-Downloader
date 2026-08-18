# Instagram and YouTube Media Downloader

A production-minded web application for downloading **public Instagram Reels and YouTube videos that you are authorized to download** as MP4 video or 192 kbps MP3 audio. Use the icon selector above the title to switch platforms. It does not bypass private content, login walls, DRM, or other access controls, and downloaded media is never stored permanently.

## Architecture

```text
React + Vite + Tailwind
          ↓ POST /api/download
       FastAPI
          ↓
        yt-dlp
          ↓
 FFmpeg merge/extraction
          ↓
 per-request temporary file
          ↓ streamed file response
     browser download
          ↓
 temporary directory deleted
```

The production application runs as one server: FastAPI serves both the built React interface and the API. The backend strictly validates allowlisted Instagram and YouTube hosts and supported video paths, rate-limits clients, caps concurrent work, applies download timeouts and size limits, and returns safe errors. Playlists and arbitrary download hosts are rejected. API documentation is also available from FastAPI at `/docs`.

## Prerequisites

- Python 3.11+
- Node.js 22+ (used by yt-dlp to solve YouTube player challenges)
- FFmpeg available on `PATH`

### Install FFmpeg

- **Windows:** `winget install Gyan.FFmpeg` (restart the terminal afterward), or install a build from [ffmpeg.org](https://ffmpeg.org/download.html) and add its `bin` directory to `PATH`.
- **Ubuntu/Debian:** `sudo apt update && sudo apt install ffmpeg`
- **macOS:** `brew install ffmpeg`

Confirm installation with `ffmpeg -version`.

## Local setup

Copy `.env.example` to `backend/.env` and adjust values if needed. In single-server mode, the interface and API both use `http://localhost:8000`, so no frontend API URL is needed.

### Single-server local setup

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux/macOS
source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements-dev.txt
```

Build the frontend first:

```bash
cd ../frontend
npm install
npm run build
```

Then start the only server:

```bash
cd ../backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`. Run backend tests from `backend/` with `pytest`. For optional frontend hot-reload during UI development, `npm run dev` still starts Vite separately and proxies `/api` to FastAPI.

## Docker backend

The combined image includes FFmpeg, Python, Node, yt-dlp, and its EJS challenge solver:

```bash
docker build -f backend/Dockerfile -t media-downloader .
docker run --rm -p 8000:8000 --env-file .env media-downloader
```

Deploy the same image on Render, Railway, or a VPS. The service listens on port `8000`; platforms that mandate a dynamic `PORT` can override the image command with:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

The image builds the React frontend and serves it from FastAPI, so only one container and one exposed port are required.

## Deployment

### Deploy to Render

You can deploy this application directly to Render. We have pre-configured a `render.yaml` blueprint with the correct environment variables, Docker context, and health check endpoints.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/MukundIMSharma/Reel-Downloader)

#### Manual Deployment Settings on Render:
If you prefer to set up the Web Service manually on Render, use the following configurations:
- **Language/Runtime:** `Docker`
- **Root Directory:** (leave blank)
- **Dockerfile Path:** `backend/Dockerfile`
- **Docker Build Context:** `.`
- **Health Check Path:** `/api/health`
- **Start Command:** (leave blank)

## API

### `GET /api/health`

Response:

```json
{"status": "ok"}
```

### `POST /api/download`

Request body:

```json
{
  "url": "https://www.instagram.com/reel/SHORTCODE/",
  "format": "mp4"
}
```

YouTube watch, Shorts, live, embed, and `youtu.be` video URLs are also accepted, for example:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "format": "mp3"
}
```

`format` must be `mp4` or `mp3`. On success, the endpoint returns a file attachment named `video.mp4` or `audio.mp3`. Errors use a JSON body such as:

```json
{"error": "Invalid Instagram or YouTube video URL"}
```

Common status codes are `400` for invalid URLs, `422` for invalid formats or unavailable media, `429` for rate limiting, and `503` when all download slots are busy.

## Configuration

| Variable | Default | Purpose |
|---|---:|---|
| `MAX_CONCURRENT_DOWNLOADS` | `2` | Maximum active yt-dlp jobs per process |
| `DOWNLOAD_TIMEOUT_SECONDS` | `120` | Per-download timeout |
| `MAX_DOWNLOAD_SIZE_MB` | `250` | yt-dlp file-size ceiling |
| `RATE_LIMIT_REQUESTS` | `10` | Requests allowed per client/window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | In-memory rate-limit window |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated CORS origins |
| `ALLOWED_ORIGIN_REGEX` | local hosts on any port | Development-only CORS origin pattern; clear it in production |
| `VITE_API_BASE_URL` | `http://localhost:8000` | Frontend API origin, used at build time |

The rate limiter is deliberately small-deployment oriented and process-local. Multi-instance production deployments should enforce a shared limit at a reverse proxy or API gateway.

## Limitations and responsible use

Instagram and YouTube frequently change their pages and delivery mechanisms, which can temporarily break yt-dlp extraction until yt-dlp is updated. Only individual, publicly accessible videos are supported; playlists, private, restricted, login-required, removed, or region-blocked media will fail. No platform credentials are accepted or stored. Ensure that you own the content or have the creator’s permission and comply with applicable laws and platform terms.
