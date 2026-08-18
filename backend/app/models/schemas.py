from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DownloadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    format: Literal["mp4", "mp3"]
    model_config = ConfigDict(str_strip_whitespace=True)


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"

