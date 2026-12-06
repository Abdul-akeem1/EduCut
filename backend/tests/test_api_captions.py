from fastapi.testclient import TestClient

from app.main import app
from app.schemas import CaptionSegment
from app.services.captions import to_srt, to_vtt

client = TestClient(app)

CAPTIONS = [
    {"start": 0.0, "end": 2.46, "text": "Hello, this is my demo."},
    {"start": 2.46, "end": 5.0, "text": "Um, so the café results — 95 % 🎓"},
]
SEGMENTS = [CaptionSegment(**caption) for caption in CAPTIONS]


def export(file_format, captions=CAPTIONS):
    return client.post(f"/api/captions/{file_format}", json={"captions": captions})


def test_srt_file():
    response = export("srt")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/x-subrip; charset=utf-8"
    assert response.text == to_srt(SEGMENTS)


def test_vtt_file():
    response = export("vtt")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/vtt; charset=utf-8"
    assert response.text == to_vtt(SEGMENTS)


def test_caption_text_is_not_changed():
    # Filler words, accents, symbols and emoji are kept exactly as the student said them
    for file_format in ("srt", "vtt"):
        body = export(file_format).content.decode("utf-8")
        for caption in CAPTIONS:
            assert f"\n{caption['text']}\n" in body


def test_no_captions_gives_an_empty_file():
    assert export("srt", []).text == ""
    assert export("vtt", []).text == "WEBVTT\n"


def test_other_formats_are_rejected():
    assert export("txt").status_code == 422
