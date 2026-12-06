import json
import socket

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_transcriber
from tests.fakes import FakeTranscriber

REQUIREMENTS = '{"maxDurationSeconds": 60, "captionsRequired": true, "requiredSections": []}'


@pytest.fixture
def work_root(tmp_path, monkeypatch, fresh_settings):
    """Put each analysis's temporary folder where the test can look inside."""
    root = tmp_path / "work"
    monkeypatch.setenv("EDUCUT_TEMP_DIR", str(root))
    return root


@pytest.fixture
def fake():
    fake = FakeTranscriber()
    app.dependency_overrides[get_transcriber] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    # Return 500 responses instead of raising, as the real server does
    return TestClient(app, raise_server_exceptions=False)


def analyse(client, video, requirements=REQUIREMENTS):
    with video.open("rb") as file:
        return client.post(
            "/api/analyse",
            files={"video": (video.name, file, "video/mp4")},
            data={"requirements": requirements},
        )


def test_returns_the_result_the_frontend_expects(client, fake, sample_video, work_root):
    response = analyse(client, sample_video)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"durationSeconds", "captions", "checks"}
    assert body["durationSeconds"] == pytest.approx(3.0, abs=0.1)
    assert body["captions"][0] == {"start": 0.0, "end": 1.5, "text": "Hello, this is my demo."}
    length, captions = body["checks"]
    # No "at" when there is nothing to jump to, matching `at?: number` in analysis.ts
    assert length == {
        "id": "length",
        "requirement": "Maximum length 1:00",
        "status": "met",
        "measured": "0:03 of 1:00 maximum (0:57 under)",
        "message": "The video length meets the requirement.",
    }
    assert captions["status"] == "needs_review"


def test_a_video_over_the_limit_has_a_time_to_jump_to(client, fake, sample_video, work_root):
    response = analyse(client, sample_video, '{"maxDurationSeconds": 2}')

    [length] = response.json()["checks"]
    assert length["status"] == "not_met"
    assert length["at"] == 2


def test_the_uploaded_video_is_not_changed(client, fake, sample_video, work_root):
    analyse(client, sample_video)

    # The fake looked at the stored upload after it was probed and its audio extracted
    assert fake.videos_seen == [sample_video.read_bytes()]


def test_temporary_files_are_deleted_after_an_analysis(client, fake, sample_video, work_root):
    assert analyse(client, sample_video).status_code == 200

    assert list(work_root.iterdir()) == []


def test_an_unreadable_video_gets_a_clear_message(client, fake, tmp_path, work_root):
    not_a_video = tmp_path / "notes.mp4"
    not_a_video.write_text("this is not a video")

    response = analyse(client, not_a_video)

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail.startswith("Could not read notes.mp4: ")  # the student's own file name
    assert detail.count("notes.mp4") == 1
    assert str(tmp_path) not in detail  # never the server's folders
    assert fake.audio_seconds == []  # stopped before transcription
    assert list(work_root.iterdir()) == []


def test_temporary_files_are_deleted_when_transcription_fails(client, sample_video, work_root):
    app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber(error=RuntimeError("GPU out of memory"))
    try:
        response = analyse(client, sample_video)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 500
    assert list(work_root.iterdir()) == []


@pytest.mark.parametrize(
    "requirements, problem",
    [
        ("not json", "Invalid JSON"),
        ('{"minDurationSeconds": 300, "maxDurationSeconds": 180}', "The minimum length is longer than the maximum."),
        ('{"maxDurationSeconds": -5}', "maxDurationSeconds: Input should be greater than 0"),
        (json.dumps({"requiredSections": [f"Section {n}" for n in range(11)]}),
         "requiredSections: List should have at most 10 items"),
    ],
)
def test_invalid_requirements_get_a_clear_message(client, fake, sample_video, work_root, requirements, problem):
    response = analyse(client, sample_video, requirements)

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail.startswith("Invalid requirements: ")
    assert problem in detail
    assert fake.audio_seconds == []  # nothing was processed


def test_no_connections_leave_this_computer_during_an_analysis(client, fake, sample_video, work_root, monkeypatch):
    """Covers connections made from Python. FFmpeg only reads local files."""
    real_connect = socket.socket.connect

    def local_only(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError(f"EduCut tried to connect to {host}")
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)

    assert analyse(client, sample_video).status_code == 200


def test_a_video_with_no_sound_is_still_checked(client, fake, silent_video, work_root):
    response = analyse(client, silent_video, '{"maxDurationSeconds": 60, "captionsRequired": true}')

    assert response.status_code == 200
    body = response.json()
    assert body["captions"] == []
    assert [check["status"] for check in body["checks"]] == ["met", "needs_review"]
    assert list(work_root.iterdir()) == []
