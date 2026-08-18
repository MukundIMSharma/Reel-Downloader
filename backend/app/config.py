from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    max_concurrent_downloads: int = Field(2, ge=1, le=10)
    download_timeout_seconds: int = Field(120, ge=15, le=600)
    max_download_size_mb: int = Field(250, ge=10, le=1000)
    rate_limit_requests: int = Field(10, ge=1, le=100)
    rate_limit_window_seconds: int = Field(60, ge=10, le=3600)
    allowed_origins: str = "http://localhost:5173"
    allowed_origin_regex: str | None = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
