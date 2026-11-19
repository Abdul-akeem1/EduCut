import pytest

from app.schemas import CaptionSegment
from app.services.captions import format_timestamp, to_srt, to_vtt

CAPTIONS = [
    CaptionSegment(start=0.0, end=2.46, text="Hello, this is my demo."),
    CaptionSegment(start=2.46, end=5.0, text="Here is the method."),
]


@pytest.mark.parametrize(
    ("seconds", "separator", "expected"),
    [
        (0, ",", "00:00:00,000"),
        (2.46, ",", "00:00:02,460"),
        (61.5, ".", "00:01:01.500"),
        (3725.25, ".", "01:02:05.250"),
        (-1, ",", "00:00:00,000"),
    ],
)
def test_format_timestamp(seconds, separator, expected):
    assert format_timestamp(seconds, separator) == expected


def test_to_srt():
    assert to_srt(CAPTIONS) == (
        "1\n"
        "00:00:00,000 --> 00:00:02,460\n"
        "Hello, this is my demo.\n"
        "\n"
        "2\n"
        "00:00:02,460 --> 00:00:05,000\n"
        "Here is the method.\n"
    )


def test_to_vtt():
    assert to_vtt(CAPTIONS) == (
        "WEBVTT\n"
        "\n"
        "00:00:00.000 --> 00:00:02.460\n"
        "Hello, this is my demo.\n"
        "\n"
        "00:00:02.460 --> 00:00:05.000\n"
        "Here is the method.\n"
    )


def test_caption_text_is_written_unchanged():
    text = "Um, so — I think it's, like, 50% done?"
    captions = [CaptionSegment(start=0, end=1, text=text)]

    assert text in to_srt(captions)
    assert text in to_vtt(captions)


def test_no_captions():
    assert to_srt([]) == ""
    assert to_vtt([]) == "WEBVTT\n"
