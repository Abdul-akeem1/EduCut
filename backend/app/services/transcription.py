"""Speech-to-text with Whisper, kept behind one small interface.

The rest of the app only calls transcribe(). The Whisper engine can be swapped
(for example for a cloud service later) by writing another class with the same
transcribe() method, and tests use a fake one so they don't need a model.
"""

from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.config import get_settings
from app.cuda_libs import add_cuda_libs
from app.schemas import CaptionSegment

# float16 is fastest on NVIDIA GPUs, int8 on the CPU (see docs/whisper-speed-test.md)
COMPUTE_TYPE = {"cuda": "float16", "cpu": "int8"}


class Transcriber(Protocol):
    def transcribe(self, audio_path: Path) -> list[CaptionSegment]: ...


def gpu_available() -> bool:
    add_cuda_libs()
    import ctranslate2

    return ctranslate2.get_cuda_device_count() > 0


def choose_device_and_model() -> tuple[str, str]:
    """Pick the device and model size from the settings."""
    settings = get_settings()
    device = settings.whisper_device
    if device == "auto":
        device = "cuda" if gpu_available() else "cpu"
    if device not in COMPUTE_TYPE:
        raise ValueError(f"Unknown Whisper device: {device!r} (use auto, cuda or cpu)")
    model = settings.whisper_model if device == "cuda" else settings.whisper_cpu_model
    return device, model


@lru_cache
def load_model(model_size: str, device: str):
    """Load a Whisper model once and reuse it (loading takes about 5 seconds)."""
    add_cuda_libs()
    from faster_whisper import WhisperModel

    return WhisperModel(model_size, device=device, compute_type=COMPUTE_TYPE[device])


class WhisperTranscriber:
    def __init__(self, model=None, language: str | None = None):
        # A model can be passed in for testing; otherwise one is loaded on first use
        self._model = model
        self.language = language or get_settings().whisper_language

    @property
    def model(self):
        if self._model is None:
            device, model_size = choose_device_and_model()
            self._model = load_model(model_size, device)
        return self._model

    def transcribe(self, audio_path: Path) -> list[CaptionSegment]:
        segments, _info = self.model.transcribe(str(audio_path), language=self.language)
        captions = []
        for segment in segments:  # Whisper does the work as this generator is read
            text = segment.text.strip()
            if text:
                captions.append(
                    CaptionSegment(start=round(segment.start, 2), end=round(segment.end, 2), text=text)
                )
        return captions


def transcribe(audio_path: Path, transcriber: Transcriber | None = None) -> list[CaptionSegment]:
    """Return timed caption segments for an audio file.

    Captions are produced for the student to review. EduCut never changes what
    the student said.
    """
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path.name}")
    return (transcriber or WhisperTranscriber()).transcribe(audio_path)
