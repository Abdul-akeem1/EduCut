import shutil
import subprocess

import pytest

from app.config import get_settings


@pytest.fixture
def sample_video(tmp_path):
    """A 3-second test video (colour bars + a 440 Hz tone) made with FFmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None or shutil.which("ffprobe") is None:
        pytest.skip("FFmpeg is not installed")
    path = tmp_path / "sample.mp4"
    subprocess.run(
        [ffmpeg, "-nostdin", "-y",
         "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=25",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=3:sample_rate=44100",
         "-ac", "2", "-shortest", str(path)],
        check=True, capture_output=True,
    )
    return path


@pytest.fixture
def silent_video(tmp_path):
    """A 3-second test video with no sound track, like many screen recordings."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None or shutil.which("ffprobe") is None:
        pytest.skip("FFmpeg is not installed")
    path = tmp_path / "silent.mp4"
    subprocess.run(
        [ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=25", str(path)],
        check=True, capture_output=True,
    )
    return path


@pytest.fixture
def make_media(tmp_path):
    """Make a small test file with FFmpeg, e.g. make_media("talk.mov", *VIDEO, *TONE).

    VIDEO and TONE are in tests/helpers.py.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None or shutil.which("ffprobe") is None:
        pytest.skip("FFmpeg is not installed")

    def make(name: str, *args: str):
        path = tmp_path / name
        subprocess.run([ffmpeg, "-nostdin", "-y", *args, str(path)], check=True, capture_output=True)
        return path

    return make


@pytest.fixture
def fresh_settings():
    """Clear cached settings so a test can set its own EDUCUT_* variables."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
