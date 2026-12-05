"""Data shapes returned by the API. Mirrored in frontend/src/types/analysis.ts."""

from typing import Literal

from pydantic import BaseModel


class CaptionSegment(BaseModel):
    start: float  # seconds from the start of the video
    end: float
    text: str


CheckStatus = Literal["met", "not_met", "needs_review"]


class CheckResult(BaseModel):
    """The result of checking one requirement against the video."""

    id: str
    requirement: str  # e.g. "Maximum length 5:00"
    status: CheckStatus
    measured: str  # e.g. "4:12 of 5:00 maximum (0:48 under)"
    message: str
    at: float | None = None  # seconds to jump to in the player, if relevant
