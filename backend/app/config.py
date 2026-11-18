from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings. Each one can be overridden with an EDUCUT_* environment
    variable or a backend/.env file, so nothing is hard-coded."""

    model_config = SettingsConfigDict(env_prefix="EDUCUT_", env_file=".env")

    # Whisper model size: tiny, base, small, medium (chosen after the speed test in #4)
    whisper_model: str = "small"
    # "cuda" for the GPU, "cpu" as a fallback
    whisper_device: str = "cuda"
    # FFmpeg executable: a name on PATH or a full path
    ffmpeg_path: str = "ffmpeg"
    # Folder for temporary uploads, deleted after processing
    temp_dir: str = "tmp"
    max_upload_mb: int = 500
    # Frontend dev server allowed to call the API
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
