"""M1: only videos EduCut can check get through, with one message per problem."""

import io
import re

import pytest

from app.config import Settings
from app.services.media import MediaError
from app.services.validation import (
    UnsupportedFormat,
    UploadTooLarge,
    check_duration,
    check_video,
    save_upload,
    upload_name,
)
from tests.helpers import TONE, VIDEO, sha256

MB = 1024 * 1024


@pytest.fixture
def limits(monkeypatch, fresh_settings):
    """Set the upload limits for one test."""

    def set_limits(upload_mb=None, duration_minutes=None):
        if upload_mb is not None:
            monkeypatch.setenv("EDUCUT_MAX_UPLOAD_MB", str(upload_mb))
        if duration_minutes is not None:
            monkeypatch.setenv("EDUCUT_MAX_DURATION_MINUTES", str(duration_minutes))

    return set_limits


# N4: uploads are saved under random names, never the browser's file name


@pytest.mark.parametrize(
    "original, extension",
    [("talk.mp4", ".mp4"), ("Talk.MOV", ".mov"), ("talk.webm", ".webm"),
     ("talk.avi", ""), ("talk", ""), ("../../x.mp4", ".mp4"), ("talk.mp4; rm -rf ~", "")],
)
def test_an_upload_is_saved_under_a_random_name_with_only_an_allowed_extension(original, extension):
    assert re.fullmatch(r"[0-9a-f]{32}" + re.escape(extension), upload_name(original))


def test_every_upload_gets_a_new_name():
    assert upload_name("talk.mp4") != upload_name("talk.mp4")


def test_the_longest_video_is_15_minutes_by_default(monkeypatch):
    monkeypatch.delenv("EDUCUT_MAX_DURATION_MINUTES", raising=False)
    assert Settings(_env_file=None).max_duration_minutes == 15


# Videos that are accepted


def test_an_mp4_with_sound_is_accepted(sample_video):
    assert check_video(sample_video) == pytest.approx(3.0, abs=0.1)


def test_a_mov_is_accepted(make_media):
    mov = make_media("talk.mov", *VIDEO, *TONE, "-c:v", "libx264", "-c:a", "aac", "-shortest")
    assert check_video(mov) == pytest.approx(3.0, abs=0.1)


def test_a_webm_is_accepted(make_media):
    webm = make_media("talk.webm", *VIDEO, *TONE, "-c:v", "libvpx", "-deadline", "realtime",
                      "-c:a", "libopus", "-shortest")
    assert check_video(webm) == pytest.approx(3.0, abs=0.1)


def test_the_real_format_counts_not_the_extension(make_media):
    # An MP4 with the wrong extension is still an MP4
    mp4 = make_media("talk.avi", *VIDEO, *TONE, "-c:v", "libx264", "-c:a", "aac", "-shortest", "-f", "mp4")
    assert check_video(mp4) == pytest.approx(3.0, abs=0.1)


def test_checking_never_changes_the_video(sample_video):
    before = sha256(sample_video)

    check_video(sample_video)

    assert sha256(sample_video) == before


# The six problems, each with its own message


def test_wrong_format_an_avi_renamed_to_mp4(make_media):
    avi = make_media("talk.mp4", *VIDEO, *TONE, "-c:v", "mpeg4", "-c:a", "pcm_s16le", "-shortest", "-f", "avi")

    with pytest.raises(UnsupportedFormat, match=r"^talk\.mp4 is not an MP4, MOV or WebM video\.$"):
        check_video(avi)


def test_wrong_format_an_mkv_renamed_to_webm(make_media):
    # FFprobe calls MKV and WebM by the same name, so the codecs tell them apart
    mkv = make_media("talk.webm", *VIDEO, *TONE, "-c:v", "libx264", "-c:a", "aac", "-shortest", "-f", "matroska")

    with pytest.raises(UnsupportedFormat, match="is not an MP4, MOV or WebM video"):
        check_video(mkv)


def test_too_big_stops_saving_as_soon_as_the_limit_is_passed(tmp_path, limits):
    limits(upload_mb=1)
    upload = CountingReader(size=50 * MB)

    with pytest.raises(UploadTooLarge, match=r"^big\.mp4 is larger than the 1 MB limit\.$"):
        save_upload(upload, tmp_path / "video.mp4", "big.mp4")

    # Stopped within one chunk of the limit instead of reading all 50 MB
    assert upload.bytes_read <= 2 * MB


def test_an_upload_exactly_at_the_size_limit_is_saved(tmp_path, limits):
    limits(upload_mb=1)
    content = bytes(range(256)) * (MB // 256)

    save_upload(io.BytesIO(content), tmp_path / "video.mp4", "talk.mp4")

    assert (tmp_path / "video.mp4").read_bytes() == content


def test_one_byte_over_the_size_limit_is_too_big(tmp_path, limits):
    limits(upload_mb=1)

    with pytest.raises(UploadTooLarge):
        save_upload(io.BytesIO(b"x" * (MB + 1)), tmp_path / "video.mp4", "big.mp4")


@pytest.mark.parametrize("seconds", [900, 900.4])
def test_up_to_15_minutes_is_allowed(seconds, limits):
    limits(duration_minutes=15)
    check_duration("talk.mp4", seconds)  # no error


def test_too_long_compares_whole_seconds_like_the_length_check(limits):
    limits(duration_minutes=15)

    with pytest.raises(MediaError, match=r"^talk\.mp4 is 15:01 long, over the 15:00 limit\.$"):
        check_duration("talk.mp4", 900.5)


def test_too_long_uses_the_setting(make_media, limits):
    limits(duration_minutes=1)
    long_video = make_media("long.mp4", "-f", "lavfi", "-i", "testsrc=duration=61:size=32x32:rate=1",
                            "-f", "lavfi", "-i", "sine=duration=61:sample_rate=8000",
                            "-c:v", "libx264", "-c:a", "aac", "-shortest")

    with pytest.raises(MediaError, match=r"^long\.mp4 is 1:01 long, over the 1:00 limit\.$"):
        check_video(long_video)


def test_cannot_be_read(tmp_path):
    not_a_video = tmp_path / "notes.mp4"
    not_a_video.write_text("this is not a video")

    with pytest.raises(MediaError, match=r"^Could not read notes\.mp4: ") as error:
        check_video(not_a_video)
    assert not isinstance(error.value, UnsupportedFormat)


def test_no_video_track(make_media):
    voice = make_media("voice.mp4", *TONE, "-c:a", "aac")

    with pytest.raises(MediaError, match=r"^voice\.mp4 has no video track\.$"):
        check_video(voice)


def test_no_audio_track(silent_video):
    with pytest.raises(MediaError, match=r"^silent\.mp4 has no audio track, so there is no speech to check\. "
                                         r"Check that your microphone was on when you recorded\.$"):
        check_video(silent_video)


class CountingReader:
    """A large upload that is made up as it is read, counting what was read."""

    def __init__(self, size: int):
        self.size = size
        self.bytes_read = 0

    def read(self, amount: int = -1) -> bytes:
        left = self.size - self.bytes_read
        amount = left if amount < 0 else min(amount, left)
        self.bytes_read += amount
        return b"\0" * amount
