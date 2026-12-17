from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings. Each one can be overridden with an EDUCUT_* environment
    variable or a backend/.env file, so nothing is hard-coded."""

    model_config = SettingsConfigDict(env_prefix="EDUCUT_", env_file=".env")

    # Whisper settings, chosen from the speed test (docs/whisper-speed-test.md)
    # "auto" uses the GPU if one is available, otherwise the CPU
    whisper_device: str = "auto"
    # Model used on the GPU
    whisper_model: str = "medium"
    # Smaller model used on the CPU, where medium is too slow
    whisper_cpu_model: str = "small"
    whisper_language: str = "en"
    # FFmpeg executable: a name on PATH or a full path
    ffmpeg_path: str = "ffmpeg"
    # FFprobe (installed with FFmpeg) reads a video's length without decoding it
    ffprobe_path: str = "ffprobe"
    # Folder for each analysis's upload and audio, deleted when it finishes.
    # Empty means the system temp folder, which stays out of synced folders like OneDrive.
    temp_dir: str = ""
    # Largest upload accepted, in MB (1 MB = 1024 x 1024 bytes)
    max_upload_mb: int = 500
    # Longest video accepted, in minutes
    max_duration_minutes: int = 15
    # Frontend dev server allowed to call the API
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
