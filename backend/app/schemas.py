"""Data shapes returned by the API. Mirrored in frontend/src/types/analysis.ts."""

from pydantic import BaseModel


class CaptionSegment(BaseModel):
    start: float  # seconds from the start of the video
    end: float
    text: str
