import re
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from app.config import get_settings
from app.schemas import AnalysisResult, CaptionExport, Requirements
from app.services.analysis import analyse_video, work_folder
from app.services.captions import to_srt, to_vtt
from app.services.media import MediaError
from app.services.transcription import Transcriber, WhisperTranscriber
from app.services.validation import UnsupportedFormat, UploadTooLarge, save_upload

settings = get_settings()

app = FastAPI(title="EduCut API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Used by the frontend to check the backend is running."""
    return {"status": "ok"}


def get_transcriber() -> Transcriber:
    """Whisper by default. Tests swap in a fake."""
    return WhisperTranscriber()


def parse_requirements(text: str) -> Requirements:
    """Validate the requirements JSON, with one readable message for the student."""
    try:
        return Requirements.model_validate_json(text)
    except ValidationError as error:
        problems = []
        for problem in error.errors():
            field = ".".join(str(part) for part in problem["loc"])
            message = problem["msg"].removeprefix("Value error, ")
            problems.append(f"{field}: {message}" if field else message)
        raise HTTPException(422, f"Invalid requirements: {'; '.join(problems)}") from None


@app.post("/api/analyse", response_model=AnalysisResult, response_model_exclude_none=True)
def analyse(
    video: Annotated[UploadFile, File()],
    requirements: Annotated[str, Form()],
    transcriber: Annotated[Transcriber, Depends(get_transcriber)],
) -> AnalysisResult:
    """Check an uploaded video against the student's requirements.

    A plain def, so FastAPI runs it in a worker thread while Whisper works.
    """
    parsed = parse_requirements(requirements)

    # Stored under a fixed name so the upload's name can't point outside the folder
    original_name = Path(video.filename or "the video").name
    suffix = Path(original_name).suffix.lower()
    stored_name = "video" + (suffix if re.fullmatch(r"\.[a-z0-9]{1,5}", suffix) else "")

    with work_folder() as work:
        stored = work / stored_name
        try:
            save_upload(video.file, stored, original_name)
            return analyse_video(stored, parsed, work, transcriber)
        except UploadTooLarge as error:
            raise HTTPException(413, str(error)) from None
        except UnsupportedFormat as error:
            raise HTTPException(415, str(error).replace(stored_name, original_name)) from None
        except MediaError as error:
            raise HTTPException(422, str(error).replace(stored_name, original_name)) from None


CAPTION_FILES = {
    "srt": (to_srt, "application/x-subrip"),
    "vtt": (to_vtt, "text/vtt"),
}


@app.post("/api/captions/{file_format}")
def export_captions(file_format: Literal["srt", "vtt"], body: CaptionExport) -> Response:
    """Turn captions into a file the student can upload with their video.

    The caption text is written exactly as given.
    """
    write, media_type = CAPTION_FILES[file_format]
    return Response(write(body.captions), media_type=f"{media_type}; charset=utf-8")
