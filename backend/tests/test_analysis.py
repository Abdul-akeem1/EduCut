import tempfile
from pathlib import Path

import pytest

from app.schemas import Requirements
from app.services.analysis import analyse_video, work_folder
from tests.fakes import CAPTIONS, FakeTranscriber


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


def test_a_video_with_no_sound_still_gets_its_length_checked(silent_video, tmp_path):
    before = silent_video.read_bytes()
    fake = FakeTranscriber()
    requirements = Requirements(min_duration_seconds=1, max_duration_seconds=60, captions_required=True)

    result = analyse_video(silent_video, requirements, tmp_path / "work", fake)

    assert fake.audio_seconds == []  # nothing to transcribe
    assert result.captions == []
    length, captions = result.checks
    assert (length.id, length.status) == ("length", "met")
    assert captions.status == "needs_review"
    assert "no sound track" in captions.measured
    assert silent_video.read_bytes() == before
