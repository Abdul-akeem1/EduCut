import pytest

from app.schemas import CaptionSegment
from app.services.checks import check_captions, check_length, format_duration

# Some briefs time a video from the first spoken word, so every length message says how it is measured
FROM_THE_START = "Length is measured from the start of the file to the end, not from when you start speaking."


@pytest.mark.parametrize(
    "seconds, expected",
    [(0, "0:00"), (5, "0:05"), (59.4, "0:59"), (59.5, "1:00"), (252, "4:12"), (3600, "1:00:00"), (3725, "1:02:05")],
)
def test_format_duration(seconds, expected):
    assert format_duration(seconds) == expected


# Maximum only


def test_under_the_maximum_is_met():
    result = check_length(252, max_seconds=300)
    assert result.id == "length"
    assert result.requirement == "Maximum length 5:00"
    assert result.status == "met"
    assert result.measured == "4:12 of 5:00 maximum (0:48 under)"
    assert result.at is None


def test_exactly_at_the_maximum_is_met():
    result = check_length(300, max_seconds=300)
    assert result.status == "met"
    assert result.measured == "5:00 of 5:00 maximum (exactly at the limit)"


def test_over_the_maximum_is_not_met():
    result = check_length(330, max_seconds=300)
    assert result.status == "not_met"
    assert result.measured == "5:30 of 5:00 maximum (0:30 over)"
    assert result.message == f"The video is 0:30 longer than the 5:00 maximum. {FROM_THE_START}"
    assert result.at == 300  # where the video passes the limit


# Minimum only


def test_under_the_minimum_is_not_met():
    result = check_length(160, min_seconds=180)
    assert result.requirement == "Minimum length 3:00"
    assert result.status == "not_met"
    assert result.measured == "2:40 with a 3:00 minimum (0:20 short)"
    assert result.message == f"The video is 0:20 shorter than the 3:00 minimum. {FROM_THE_START}"


def test_exactly_at_the_minimum_is_met():
    result = check_length(180, min_seconds=180)
    assert result.status == "met"
    assert result.measured == "3:00 with a 3:00 minimum (exactly at the limit)"


def test_over_the_minimum_is_met():
    result = check_length(252, min_seconds=180)
    assert result.status == "met"
    assert result.measured == "4:12 with a 3:00 minimum (1:12 above)"


# Minimum and maximum


def test_within_both_limits_is_met():
    result = check_length(252, min_seconds=180, max_seconds=300)
    assert result.requirement == "Length between 3:00 and 5:00"
    assert result.status == "met"
    assert result.measured == "4:12, allowed 3:00 to 5:00 (1:12 above the minimum, 0:48 under the maximum)"


def test_too_short_for_both_limits_is_not_met():
    result = check_length(160, min_seconds=180, max_seconds=300)
    assert result.status == "not_met"
    assert result.measured == "2:40, allowed 3:00 to 5:00 (0:20 short of the minimum)"


def test_too_long_for_both_limits_is_not_met():
    result = check_length(330, min_seconds=180, max_seconds=300)
    assert result.status == "not_met"
    assert result.measured == "5:30, allowed 3:00 to 5:00 (0:30 over the maximum)"


@pytest.mark.parametrize("length, margin", [(180, "exactly at the minimum"), (300, "exactly at the maximum")])
def test_exactly_at_either_limit_is_met(length, margin):
    result = check_length(length, min_seconds=180, max_seconds=300)
    assert result.status == "met"
    assert margin in result.measured


@pytest.mark.parametrize(
    "length, limits, message",
    [
        (252, {"max_seconds": 300}, "The video length meets the requirement."),
        (330, {"max_seconds": 300}, "The video is 0:30 longer than the 5:00 maximum."),
        (252, {"min_seconds": 180}, "The video length meets the requirement."),
        (160, {"min_seconds": 180}, "The video is 0:20 shorter than the 3:00 minimum."),
        (252, {"min_seconds": 180, "max_seconds": 300}, "The video length meets the requirement."),
        (160, {"min_seconds": 180, "max_seconds": 300}, "The video is 0:20 shorter than the 3:00 minimum."),
        (330, {"min_seconds": 180, "max_seconds": 300}, "The video is 0:30 longer than the 5:00 maximum."),
    ],
    ids=["max met", "max not met", "min met", "min not met", "both met", "both too short", "both too long"],
)
def test_the_message_says_length_is_measured_from_the_start_of_the_file(length, limits, message):
    assert check_length(length, **limits).message == f"{message} {FROM_THE_START}"


# Rounding and edge cases


def test_a_fraction_of_a_second_over_still_meets_the_maximum():
    # Container padding can add a few milliseconds to a 5:00 video
    assert check_length(300.4, max_seconds=300).status == "met"


def test_half_a_second_over_rounds_up_and_fails():
    assert check_length(300.5, max_seconds=300).status == "not_met"


def test_no_length_requirement_gives_no_check():
    assert check_length(252) is None


def test_a_minimum_longer_than_the_maximum_is_rejected():
    with pytest.raises(ValueError, match="minimum length is longer"):
        check_length(252, min_seconds=300, max_seconds=180)


# Captions


def test_generated_captions_always_need_review():
    captions = [CaptionSegment(start=0, end=1, text="Hello."), CaptionSegment(start=1, end=2, text="Thanks.")]
    result = check_captions(captions)
    assert result.id == "captions"
    assert result.status == "needs_review"
    assert result.measured == "2 caption segments generated"
    assert result.message == "Automatic captions can contain errors. Read them through while you watch the video."


def test_one_caption_is_counted_in_the_singular():
    assert check_captions([CaptionSegment(start=0, end=1, text="Hello.")]).measured == "1 caption segment generated"


def test_no_speech_found_is_not_met():
    result = check_captions([])
    assert result.id == "captions"
    assert result.status == "not_met"
    assert result.measured == "No speech found, so no captions were generated"
    assert result.message == "Check that your microphone was on and its volume was turned up when you recorded."
