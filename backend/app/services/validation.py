"""Upload checks: only videos EduCut can check get through to the analysis.

Each problem has its own message, and the video is only read, never changed.
"""

from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.config import get_settings
from app.services.checks import format_duration, whole_seconds
from app.services.media import MediaError, StreamInfo, probe_duration, probe_streams

CHUNK = 1024 * 1024

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm"}

# FFprobe names WebM and MKV files the same way, so a WebM is told apart by
# using only the codecs WebM allows
WEBM_CODECS = {"vp8", "vp9", "av1", "opus", "vorbis"}


class UploadTooLarge(Exception):
    """The upload is bigger than the size limit."""


class UnsupportedFormat(MediaError):
    """The file is a video, but not an MP4, MOV or WebM."""


def upload_name(original_name: str) -> str:
    """A new random name to save an upload under, so the browser's file name is never used in a path.

    Only an allowed extension is kept. The real format is checked from the file itself.
    """
    suffix = Path(original_name).suffix.lower()
    return uuid4().hex + (suffix if suffix in ALLOWED_EXTENSIONS else "")


def save_upload(source: BinaryIO, destination: Path, name: str) -> None:
    """Copy an upload to the work folder, stopping as soon as it passes the size limit.

    `name` is the student's file name, used in the message.
    """
    limit_mb = get_settings().max_upload_mb
    limit = limit_mb * 1024 * 1024
    saved = 0
    with destination.open("wb") as out:
        while chunk := source.read(CHUNK):
            saved += len(chunk)
            if saved > limit:
                raise UploadTooLarge(f"{name} is larger than the {limit_mb} MB limit.")
            out.write(chunk)


def is_allowed_format(info: StreamInfo) -> bool:
    """MP4, MOV or WebM, going by what is in the file rather than its extension."""
    if info.format_names & {"mov", "mp4"}:
        return True
    if "webm" in info.format_names:
        return set(info.video_codecs + info.audio_codecs) <= WEBM_CODECS
    return False


def check_duration(name: str, seconds: float) -> None:
    """Reject videos over the length limit, comparing whole seconds as they are shown."""
    limit = get_settings().max_duration_minutes * 60
    if whole_seconds(seconds) > limit:
        raise MediaError(f"{name} is {format_duration(seconds)} long, over the {format_duration(limit)} limit.")


def check_video(video_path: Path) -> float:
    """Check the file can be analysed and return its length in seconds.

    Raises UnsupportedFormat for the wrong format and MediaError for the other problems.
    """
    name = video_path.name
    info = probe_streams(video_path)
    if not is_allowed_format(info):
        raise UnsupportedFormat(f"{name} is not an MP4, MOV or WebM video.")
    if not info.video_codecs:
        raise MediaError(f"{name} has no video track.")
    if not info.audio_codecs:
        raise MediaError(
            f"{name} has no audio track, so there is no speech to check. "
            "Check that your microphone was on when you recorded."
        )
    duration = probe_duration(video_path)
    check_duration(name, duration)
    return duration
