"""Data shapes used by the API. Mirrored in frontend/src/types/analysis.ts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    """camelCase in JSON, as the frontend uses, and snake_case in Python."""

    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, validate_by_alias=True, serialize_by_alias=True
    )


class CaptionSegment(ApiModel):
    start: float  # seconds from the start of the video
    end: float
    text: str


class CaptionExport(ApiModel):
    """Captions to turn into an SRT or VTT file."""

    format: Literal["srt", "vtt"]
    captions: list[CaptionSegment]


CheckStatus = Literal["met", "not_met", "needs_review"]


class CheckResult(ApiModel):
    """The result of checking one requirement against the video."""

    id: str
    requirement: str  # e.g. "Maximum length 5:00"
    status: CheckStatus
    measured: str  # e.g. "4:12 of 5:00 maximum (0:48 under)"
    message: str
    at: float | None = None  # seconds to jump to in the player, if relevant


class Requirements(ApiModel):
    """What the assignment asks for, as entered by the student.

    The caption rules are added with the full requirements form (M2).
    """

    min_duration_seconds: float | None = Field(default=None, gt=0)
    max_duration_seconds: float | None = Field(default=None, gt=0)
    captions_required: bool = False
    required_sections: list[str] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def minimum_not_above_maximum(self) -> "Requirements":
        low, high = self.min_duration_seconds, self.max_duration_seconds
        if low is not None and high is not None and low > high:
            raise ValueError("The minimum length is longer than the maximum.")
        return self


class AnalysisResult(ApiModel):
    """Everything the Report step shows."""

    duration_seconds: float
    captions: list[CaptionSegment]
    checks: list[CheckResult]
