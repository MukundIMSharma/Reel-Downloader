from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.config import Settings
from app.services.downloader import DownloadError, _download_sync


@patch("app.services.downloader.yt_dlp.YoutubeDL")
def test_downloader_enables_node_challenge_runtime(youtube_dl: MagicMock) -> None:
    youtube_dl.return_value.__enter__.return_value.extract_info.side_effect = RuntimeError("stop after options")

    with pytest.raises(DownloadError):
        _download_sync(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "mp4",
            Path(__file__).parent,
            Settings(),
            "youtube",
        )

    options = youtube_dl.call_args.args[0]
    assert options["js_runtimes"] == {"node": {}}
    assert options["extractor_args"] == {"youtube": {"player_client": ["web_embedded"]}}
    assert options["format"] == "best[ext=mp4][vcodec!=none][acodec!=none]/best"
    assert options["noplaylist"] is True
