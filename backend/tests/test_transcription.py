from types import SimpleNamespace

import pytest

from app.config import get_settings
from app.schemas import CaptionSegment
from app.services import transcription
from app.services.transcription import WhisperTranscriber, choose_device_and_model, transcribe


class FakeWhisperModel:
    """Stands in for faster_whisper.WhisperModel so tests don't need a real model."""

    def __init__(self, segments):
        self.segments = segments
        self.calls = []

    def transcribe(self, path, language=None):
        self.calls.append((path, language))
        return iter(self.segments), SimpleNamespace(duration=10.0)


def seg(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text)


@pytest.fixture
def audio_file(tmp_path):
    path = tmp_path / "audio.wav"
    path.write_bytes(b"not real audio, the fake model never reads it")
    return path


@pytest.fixture(autouse=True)
def fresh_settings(monkeypatch):
    """Clear cached settings so each test can set its own EDUCUT_* variables."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_whisper_segments_become_caption_segments(audio_file):
    model = FakeWhisperModel([seg(0.0, 2.456, " Hello, this is my demo."), seg(2.456, 5.0, " Here is the method.")])

    captions = WhisperTranscriber(model=model, language="en").transcribe(audio_file)

    assert captions == [
        CaptionSegment(start=0.0, end=2.46, text="Hello, this is my demo."),
        CaptionSegment(start=2.46, end=5.0, text="Here is the method."),
    ]
    assert model.calls == [(str(audio_file), "en")]


def test_empty_segments_are_dropped(audio_file):
    model = FakeWhisperModel([seg(0.0, 1.0, "   "), seg(1.0, 2.0, " Words.")])

    captions = WhisperTranscriber(model=model).transcribe(audio_file)

    assert [c.text for c in captions] == ["Words."]


def test_transcribe_uses_the_given_transcriber(audio_file):
    class StubTranscriber:
        def transcribe(self, audio_path):
            return [CaptionSegment(start=0, end=1, text="stub")]

    assert transcribe(audio_file, StubTranscriber())[0].text == "stub"


def test_transcribe_reports_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        transcribe(tmp_path / "missing.wav", transcriber=object())


def test_auto_uses_medium_on_the_gpu(monkeypatch):
    monkeypatch.setattr(transcription, "gpu_available", lambda: True)

    assert choose_device_and_model() == ("cuda", "medium")


def test_auto_falls_back_to_small_on_the_cpu(monkeypatch):
    monkeypatch.setattr(transcription, "gpu_available", lambda: False)

    assert choose_device_and_model() == ("cpu", "small")


def test_device_can_be_forced_with_an_environment_variable(monkeypatch):
    monkeypatch.setenv("EDUCUT_WHISPER_DEVICE", "cpu")

    assert choose_device_and_model() == ("cpu", "small")


def test_unknown_device_is_rejected(monkeypatch):
    monkeypatch.setenv("EDUCUT_WHISPER_DEVICE", "tpu")

    with pytest.raises(ValueError, match="Unknown Whisper device"):
        choose_device_and_model()
