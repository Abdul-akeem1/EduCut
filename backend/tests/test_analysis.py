import tempfile
from pathlib import Path

import pytest

from app.schemas import Requirements
from app.services.analysis import analyse_video, work_folder
from app.services.media import MediaError
from tests.fakes import CAPTIONS, FakeTranscriber
from tests.helpers import sha256


def test_audio_is_extracted_before_transcription(sample_video, tmp_path):
    fake = FakeTranscriber()

    analyse_video(sample_video, Requirements(), tmp_path / "work", fake)

    assert fake.audio_seconds == [pytest.approx(3.0, abs=0.1)]


def test_requested_checks_are_returned(sample_video, tmp_path):
    requirements = Requirements(max_duration_seconds=60, captions_required=True)

    result = analyse_video(sample_video, requirements, tmp_path / "work", FakeTranscriber())

    assert result.duration_seconds == pytest.approx(3.0, abs=0.1)
    assert result.captions == CAPTIONS
    assert [(check.id, check.status) for check in result.checks] == [("length", "met"), ("captions", "needs_review")]


def test_no_speech_found_fails_the_captions_check(sample_video, tmp_path):
    before = sha256(sample_video)
    requirements = Requirements(max_duration_seconds=60, captions_required=True)

    # The sample video's sound is a tone, so there is sound but no speech
    result = analyse_video(sample_video, requirements, tmp_path / "work", FakeTranscriber(captions=[]))

    assert result.captions == []
    assert [(check.id, check.status) for check in result.checks] == [("length", "met"), ("captions", "not_met")]
    assert sha256(sample_video) == before


def test_checks_not_asked_for_are_left_out(sample_video, tmp_path):
    result = analyse_video(sample_video, Requirements(), tmp_path / "work", FakeTranscriber())

    assert result.checks == []
    assert result.captions == CAPTIONS  # captions are still returned for review and export


def test_analysis_never_changes_the_video(sample_video, tmp_path):
    before = sample_video.read_bytes()

    analyse_video(sample_video, Requirements(max_duration_seconds=60, captions_required=True),
                  tmp_path / "work", FakeTranscriber())

    assert sample_video.read_bytes() == before


def test_work_folder_is_deleted_afterwards(tmp_path, monkeypatch, fresh_settings):
    monkeypatch.setenv("EDUCUT_TEMP_DIR", str(tmp_path / "work"))

    with work_folder() as folder:
        (folder / "audio.wav").write_bytes(b"audio")

    assert not folder.exists()


def test_work_folder_is_deleted_when_the_analysis_fails(tmp_path, monkeypatch, fresh_settings):
    monkeypatch.setenv("EDUCUT_TEMP_DIR", str(tmp_path / "work"))

    with pytest.raises(RuntimeError), work_folder() as folder:
        (folder / "audio.wav").write_bytes(b"audio")
        raise RuntimeError("transcription failed")

    assert not folder.exists()


def test_work_folder_defaults_to_the_system_temp_folder(monkeypatch, fresh_settings):
    monkeypatch.delenv("EDUCUT_TEMP_DIR", raising=False)

    with work_folder() as folder:
        assert folder.parent == Path(tempfile.gettempdir()) / "educut"


def test_a_video_with_no_sound_is_rejected_before_transcription(silent_video, tmp_path):
    before = sha256(silent_video)
    fake = FakeTranscriber()

    with pytest.raises(MediaError, match="has no audio track"):
        analyse_video(silent_video, Requirements(max_duration_seconds=60), tmp_path / "work", fake)

    assert fake.audio_seconds == []  # nothing was transcribed
    assert sha256(silent_video) == before
