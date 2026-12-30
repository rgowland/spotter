"""Application settings, read from environment variables and the .env file."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LogLevel(StrEnum):
    """Supported logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class LLMProvider(StrEnum):
    """Language model providers (ADR 003); NONE uses deterministic templates only."""

    NONE = "none"
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


class Settings(BaseSettings):
    """All runtime configuration. Nothing here may be hard-coded elsewhere in the app.

    `PORT` has no default on purpose: it must come from `.env` (see the shared port
    registry), so a port is never baked into source.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    host: str = "127.0.0.1"
    port: int = Field(ge=1, le=65535)
    data_dir: Path = Path("data")
    log_dir: Path = Path("logs")
    log_level: LogLevel = LogLevel.INFO
    database_url: str | None = None
    llm_provider: LLMProvider = LLMProvider.NONE
    eval_data_dir: Path | None = None
    session_days: int = Field(default=14, ge=1, le=90)
    secure_cookies: bool = False
    photo_max_px: int = Field(default=2400, ge=400, le=8000)
    upload_max_mb: int = Field(default=25, ge=1, le=500)
    ffmpeg_path: str = "ffmpeg"
    video_upload_max_mb: int = Field(default=500, ge=1, le=4000)
    video_max_seconds: int = Field(default=180, ge=1, le=1800)
    video_fps: int = Field(default=30, ge=10, le=60)
    video_max_px: int = Field(default=1280, ge=320, le=3840)

    @property
    def media_dir(self) -> Path:
        """Directory where users' media files are stored."""
        return self.data_dir / "media"

    @property
    def weights_dir(self) -> Path:
        """Directory for model files fetched by scripts/download_models.py (never committed)."""
        return self.data_dir / "weights"

    def resolved_database_url(self) -> str:
        """Return the database URL, defaulting to a SQLite file in the data directory.

        Returns:
            A SQLAlchemy database URL.
        """
        if self.database_url:
            return self.database_url
        return f"sqlite:///{self.data_dir / 'spotter.db'}"


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process.

    Returns:
        The application settings.

    Raises:
        pydantic.ValidationError: If a required setting (e.g. PORT) is missing or invalid.
    """
    return Settings()
