"""Video and audio handling with FFmpeg."""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings

# Whisper works on 16 kHz mono audio, so extracting in that format avoids a
# second conversion and keeps the file small.
SAMPLE_RATE = 16_000


class MediaError(Exception):
    """The file could not be read or converted, e.g. it is not a video."""


def _find_tool(configured: str, name: str, variable: str) -> str:
    found = shutil.which(configured)
    if found is None:
        raise MediaError(f"{name} was not found ('{configured}'). Install FFmpeg or set {variable}.")
    return found


def find_ffmpeg() -> str:
    """Return the path to the ffmpeg executable, or raise MediaError."""
    return _find_tool(get_settings().ffmpeg_path, "FFmpeg", "EDUCUT_FFMPEG_PATH")


def find_ffprobe() -> str:
    """Return the path to the ffprobe executable, or raise MediaError."""
    return _find_tool(get_settings().ffprobe_path, "FFprobe", "EDUCUT_FFPROBE_PATH")


def _error_line(stderr: str, video_path: Path) -> str:
    """Last line of FFmpeg's error output, without the server's folder path."""
    last_line = (stderr.strip().splitlines() or ["unknown error"])[-1]
    # Callers already name the file, so drop FFprobe's "<file>: " prefix
    return last_line.replace(str(video_path), video_path.name).removeprefix(f"{video_path.name}: ")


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
        raise MediaError(
            f"Could not extract audio from {video_path.name}: {_error_line(result.stderr, video_path)}"
        )
    return output_path


def _probe(video_path: Path, entries: str) -> dict:
    command = [find_ffprobe(), "-v", "error", "-show_entries", entries, "-of", "json", str(video_path)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise MediaError(f"Could not read {video_path.name}: {_error_line(result.stderr, video_path)}")
    return json.loads(result.stdout or "{}")


@dataclass(frozen=True)
class StreamInfo:
    """What a file contains, as FFprobe reports it."""

    format_names: frozenset[str]  # e.g. {"mov", "mp4", "m4a", ...} for MP4 and MOV files
    video_codecs: tuple[str, ...]  # cover pictures are not counted as video
    audio_codecs: tuple[str, ...]


def probe_streams(video_path: Path) -> StreamInfo:
    """Read the file's real format and the codec of each track.

    Only the file's metadata is read, and the original video is never modified.
    """
    if not video_path.is_file():
        raise MediaError(f"File not found: {video_path.name}")
    data = _probe(video_path, "format=format_name:stream=codec_type,codec_name:stream_disposition=attached_pic")
    streams = data.get("streams", [])

    def codecs(kind: str) -> tuple[str, ...]:
        return tuple(
            stream.get("codec_name", "")
            for stream in streams
            if stream.get("codec_type") == kind and not stream.get("disposition", {}).get("attached_pic")
        )

    names = data.get("format", {}).get("format_name", "")
    return StreamInfo(frozenset(names.split(",")), codecs("video"), codecs("audio"))


def probe_duration(video_path: Path) -> float:
    """Return the length of a video in seconds, read with FFprobe.

    Only metadata and packet timestamps are read. Nothing is decoded or
    re-encoded, and the original video is never modified.
    """
    if not video_path.is_file():
        raise MediaError(f"File not found: {video_path.name}")

    duration = _probe(video_path, "format=duration").get("format", {}).get("duration")
    if duration is None:
        # Browser recordings (WebM) often have no length in the header, so use
        # the end of the last packet instead.
        packets = _probe(video_path, "packet=pts_time,duration_time").get("packets", [])
        ends = [
            float(p["pts_time"]) + float(p.get("duration_time", 0))
            for p in packets
            if "pts_time" in p
        ]
        duration = max(ends, default=None)

    if duration is None or float(duration) <= 0:
        raise MediaError(f"Could not read the length of {video_path.name}")
    return float(duration)
