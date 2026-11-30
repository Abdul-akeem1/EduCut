import shutil
import subprocess
import wave

import pytest

from app.config import get_settings
from app.services.media import SAMPLE_RATE, MediaError, extract_audio, probe_duration

ffmpeg = shutil.which("ffmpeg")
ffprobe = shutil.which("ffprobe")
needs_ffmpeg = pytest.mark.skipif(ffmpeg is None or ffprobe is None, reason="FFmpeg is not installed")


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


@pytest.fixture
def streamed_webm(tmp_path):
    """A 3-second WebM written as a stream, like a browser recording, so its
    header has no duration."""
    path = tmp_path / "recording.webm"
    with path.open("wb") as out:
        subprocess.run(
            [ffmpeg, "-nostdin",
             "-f", "lavfi", "-i", "testsrc=duration=3:size=160x120:rate=25",
             "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
             "-c:v", "libvpx", "-deadline", "realtime", "-c:a", "libopus",
             "-shortest", "-f", "webm", "-"],
            check=True, stdout=out, stderr=subprocess.DEVNULL,
        )
    return path


@pytest.fixture
def fresh_settings():
    """Clear cached settings so a test can set its own EDUCUT_* variables."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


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


@needs_ffmpeg
def test_probe_duration_reads_the_video_length(sample_video):
    assert probe_duration(sample_video) == pytest.approx(3.0, abs=0.1)


@needs_ffmpeg
def test_probe_duration_leaves_original_video_unchanged(sample_video):
    before = sample_video.read_bytes()

    probe_duration(sample_video)

    assert sample_video.read_bytes() == before


@needs_ffmpeg
def test_probe_duration_works_when_the_header_has_no_length(streamed_webm):
    header = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(streamed_webm)],
        capture_output=True, text=True, check=True,
    )
    assert header.stdout.strip() == "N/A"  # the fallback is really needed

    assert probe_duration(streamed_webm) == pytest.approx(3.0, abs=0.1)


@needs_ffmpeg
def test_probe_duration_rejects_a_file_that_is_not_a_video(tmp_path):
    not_a_video = tmp_path / "notes.mp4"
    not_a_video.write_text("this is not a video")

    with pytest.raises(MediaError, match="Could not read notes.mp4") as error:
        probe_duration(not_a_video)
    # The student sees the file name, never the server's folders
    assert str(tmp_path) not in str(error.value)


def test_probe_duration_reports_a_missing_file(tmp_path):
    with pytest.raises(MediaError, match="File not found"):
        probe_duration(tmp_path / "missing.mp4")


def test_probe_duration_explains_a_missing_ffprobe(tmp_path, monkeypatch, fresh_settings):
    monkeypatch.setenv("EDUCUT_FFPROBE_PATH", "no-such-ffprobe")
    video = tmp_path / "video.mp4"
    video.write_bytes(b"any file")

    with pytest.raises(MediaError, match="FFprobe was not found.*EDUCUT_FFPROBE_PATH"):
        probe_duration(video)
