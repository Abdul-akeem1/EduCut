import shutil
import subprocess
import wave

import pytest

from app.services.media import SAMPLE_RATE, MediaError, extract_audio

ffmpeg = shutil.which("ffmpeg")
needs_ffmpeg = pytest.mark.skipif(ffmpeg is None, reason="FFmpeg is not installed")


@pytest.fixture
def sample_video(tmp_path):
    """A 3-second test video (colour bars + a 440 Hz tone) made with FFmpeg."""
    path = tmp_path / "sample.mp4"
    subprocess.run(
        [ffmpeg, "-nostdin", "-y",
         "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=25",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=3:sample_rate=44100",
         "-ac", "2", "-shortest", str(path)],
        check=True, capture_output=True,
    )
    return path


@needs_ffmpeg
def test_extract_audio_makes_16khz_mono_wav(sample_video, tmp_path):
    output = extract_audio(sample_video, tmp_path / "audio.wav")

    with wave.open(str(output)) as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == SAMPLE_RATE
        duration = wav.getnframes() / wav.getframerate()
    assert duration == pytest.approx(3.0, abs=0.1)


@needs_ffmpeg
def test_extract_audio_leaves_original_video_unchanged(sample_video, tmp_path):
    before = sample_video.read_bytes()

    extract_audio(sample_video, tmp_path / "audio.wav")

    assert sample_video.read_bytes() == before


@needs_ffmpeg
def test_extract_audio_rejects_a_file_that_is_not_a_video(tmp_path):
    not_a_video = tmp_path / "notes.mp4"
    not_a_video.write_text("this is not a video")

    with pytest.raises(MediaError, match="Could not extract audio"):
        extract_audio(not_a_video, tmp_path / "audio.wav")


def test_extract_audio_reports_a_missing_file(tmp_path):
    with pytest.raises(MediaError, match="File not found"):
        extract_audio(tmp_path / "missing.mp4", tmp_path / "audio.wav")
