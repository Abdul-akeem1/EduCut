"""Video and audio handling with FFmpeg."""

import shutil
import subprocess
from pathlib import Path

from app.config import get_settings

# Whisper works on 16 kHz mono audio, so extracting in that format avoids a
# second conversion and keeps the file small.
SAMPLE_RATE = 16_000


class MediaError(Exception):
    """The file could not be read or converted, e.g. it is not a video."""


def find_ffmpeg() -> str:
    """Return the path to the ffmpeg executable, or raise MediaError."""
    configured = get_settings().ffmpeg_path
    found = shutil.which(configured)
    if found is None:
        raise MediaError(
            f"FFmpeg was not found ('{configured}'). Install it or set EDUCUT_FFMPEG_PATH."
        )
    return found


def extract_audio(video_path: Path, output_path: Path) -> Path:
    """Extract the audio track of a video as a 16 kHz mono WAV file.

    The original video is never modified.
    """
    if not video_path.is_file():
        raise MediaError(f"File not found: {video_path.name}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        find_ffmpeg(),
        "-nostdin",
        "-y",                    # overwrite output if it exists
        "-i", str(video_path),
        "-vn",                   # drop the video stream
        "-ac", "1",              # mono
        "-ar", str(SAMPLE_RATE),
        "-c:a", "pcm_s16le",     # uncompressed 16-bit WAV
        str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode != 0 or not output_path.is_file():
        last_line = (result.stderr.strip().splitlines() or ["unknown error"])[-1]
        raise MediaError(f"Could not extract audio from {video_path.name}: {last_line}")
    return output_path
