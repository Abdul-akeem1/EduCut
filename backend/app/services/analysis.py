"""The analysis pipeline: read the video, transcribe it, then run the checks.

The video is only read, never changed, and everything stays on this computer.
"""

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.config import get_settings
from app.schemas import AnalysisResult, CheckResult, Requirements
from app.services.checks import check_captions, check_length
from app.services.media import extract_audio
from app.services.transcription import Transcriber, transcribe
from app.services.validation import check_video


@contextmanager
def work_folder() -> Iterator[Path]:
    """A private folder for one analysis, deleted afterwards even if it fails."""
    configured = get_settings().temp_dir
    root = Path(configured) if configured else Path(tempfile.gettempdir()) / "educut"
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix="analysis-") as folder:
        yield Path(folder)


def analyse_video(
    video_path: Path, requirements: Requirements, work_dir: Path, transcriber: Transcriber | None = None
) -> AnalysisResult:
    """Run every check the requirements ask for. Checks not built yet are left out."""
    # Videos EduCut can't check (wrong format, no sound, too long...) stop here,
    # before the slow transcription
    duration = check_video(video_path)
    captions = transcribe(extract_audio(video_path, work_dir / "audio.wav"), transcriber)

    checks: list[CheckResult] = []
    length = check_length(duration, requirements.min_duration_seconds, requirements.max_duration_seconds)
    if length is not None:
        checks.append(length)
    if requirements.captions_required:
        checks.append(check_captions(captions))

    return AnalysisResult(duration_seconds=duration, captions=captions, checks=checks)
