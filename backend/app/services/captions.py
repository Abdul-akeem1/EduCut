"""Write caption segments as SRT or WebVTT files.

The text is written exactly as given. EduCut never changes what the student said.
"""

from app.schemas import CaptionSegment


def format_timestamp(seconds: float, separator: str) -> str:
    """Turn seconds into HH:MM:SS,mmm (SRT) or HH:MM:SS.mmm (VTT)."""
    total_ms = round(max(seconds, 0) * 1000)
    hours, rest = divmod(total_ms, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, ms = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02}{separator}{ms:03}"


def to_srt(captions: list[CaptionSegment]) -> str:
    blocks = []
    for number, caption in enumerate(captions, start=1):
        start = format_timestamp(caption.start, ",")
        end = format_timestamp(caption.end, ",")
        blocks.append(f"{number}\n{start} --> {end}\n{caption.text}\n")
    return "\n".join(blocks)


def to_vtt(captions: list[CaptionSegment]) -> str:
    blocks = ["WEBVTT\n"]
    for caption in captions:
        start = format_timestamp(caption.start, ".")
        end = format_timestamp(caption.end, ".")
        blocks.append(f"{start} --> {end}\n{caption.text}\n")
    return "\n".join(blocks)
