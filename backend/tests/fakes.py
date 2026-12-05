import wave
from pathlib import Path

from app.schemas import CaptionSegment

CAPTIONS = [
    CaptionSegment(start=0.0, end=1.5, text="Hello, this is my demo."),
    CaptionSegment(start=1.5, end=3.0, text="Thank you for watching."),
]


class FakeTranscriber:
    """Stands in for Whisper, so tests don't need a model.

    It opens the audio it is given, which proves the audio was extracted first,
    and keeps a copy of the video it finds next to it.
    """

    def __init__(self, captions=CAPTIONS, error: Exception | None = None):
        self.captions = captions
        self.error = error
        self.audio_seconds: list[float] = []
        self.videos_seen: list[bytes] = []

    def transcribe(self, audio_path: Path) -> list[CaptionSegment]:
        with wave.open(str(audio_path)) as wav:
            self.audio_seconds.append(wav.getnframes() / wav.getframerate())
        self.videos_seen += [p.read_bytes() for p in audio_path.parent.glob("video*")]
        if self.error:
            raise self.error
        return self.captions
