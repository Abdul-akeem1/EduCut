"""Requirement checks. Each one reports on the video and never changes it."""

import math

from app.schemas import CaptionSegment, CheckResult


def whole_seconds(seconds: float) -> int:
    """Round to the nearest second, with halves going up (round() would go to even)."""
    return math.floor(seconds + 0.5)


def format_duration(seconds: float) -> str:
    """Format a length as m:ss, or h:mm:ss from one hour."""
    hours, rest = divmod(whole_seconds(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


# Some briefs time a video from the first spoken word, so the student is told how EduCut measures it
FROM_THE_START = "Length is measured from the start of the file to the end, not from when you start speaking."


def _margin(seconds: float, word: str, limit: str | None) -> str:
    if whole_seconds(seconds) == 0:
        return f"exactly at the {limit or 'limit'}"
    text = f"{format_duration(seconds)} {word}"
    return f"{text} the {limit}" if limit else text


def check_length(
    duration: float, min_seconds: float | None = None, max_seconds: float | None = None
) -> CheckResult | None:
    """Check the video length against a minimum, a maximum or both.

    Lengths are compared in whole seconds, as they are shown to the student, so
    a few milliseconds of padding in the file can't fail the check.
    Returns None when the assignment has no length requirement.
    """
    has_min, has_max = min_seconds is not None, max_seconds is not None
    if not (has_min or has_max):
        return None
    if has_min and has_max and min_seconds > max_seconds:
        raise ValueError("The minimum length is longer than the maximum.")

    length = whole_seconds(duration)
    shown = format_duration(length)
    lo = format_duration(min_seconds) if has_min else ""
    hi = format_duration(max_seconds) if has_max else ""
    both = has_min and has_max

    if both:
        requirement, measured = f"Length between {lo} and {hi}", f"{shown}, allowed {lo} to {hi}"
    elif has_max:
        requirement, measured = f"Maximum length {hi}", f"{shown} of {hi} maximum"
    else:
        requirement, measured = f"Minimum length {lo}", f"{shown} with a {lo} minimum"

    def result(status: str, difference: str, message: str, at: float | None = None) -> CheckResult:
        return CheckResult(
            id="length", requirement=requirement, status=status,
            measured=f"{measured} ({difference})", message=f"{message} {FROM_THE_START}", at=at,
        )

    if has_max and length > max_seconds:
        over = format_duration(length - max_seconds)
        # Jump to the point where the video passes the limit
        return result("not_met", f"{over} over" + (" the maximum" if both else ""),
                      f"The video is {over} longer than the {hi} maximum.", at=max_seconds)
    if has_min and length < min_seconds:
        short = format_duration(min_seconds - length)
        return result("not_met", f"{short} short" + (" of the minimum" if both else ""),
                      f"The video is {short} shorter than the {lo} minimum.")

    margins = []
    if has_min:
        margins.append(_margin(length - min_seconds, "above", "minimum" if both else None))
    if has_max:
        margins.append(_margin(max_seconds - length, "under", "maximum" if both else None))
    return result("met", ", ".join(margins), "The video length meets the requirement.")


def check_captions(captions: list[CaptionSegment]) -> CheckResult:
    """Captions are generated automatically, so the student should always read them through.

    Correcting them in EduCut comes with caption review (M4). Videos with no
    sound track are rejected before this, so no captions means no speech was heard.
    """
    if not captions:
        return CheckResult(
            id="captions", requirement="Captions required", status="not_met",
            measured="No speech found, so no captions were generated",
            message="Check that your microphone was on and its volume was turned up when you recorded.",
        )
    count = len(captions)
    return CheckResult(
        id="captions", requirement="Captions required", status="needs_review",
        measured=f"{count} caption segment{'' if count == 1 else 's'} generated",
        message="Automatic captions can contain errors. Read them through while you watch the video.",
    )
