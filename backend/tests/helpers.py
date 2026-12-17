import hashlib
from pathlib import Path

# Inputs for the make_media fixture: 3 seconds of colour bars, and a 3-second tone
VIDEO = ("-f", "lavfi", "-i", "testsrc=duration=3:size=160x120:rate=25")
TONE = ("-f", "lavfi", "-i", "sine=frequency=440:duration=3")


def sha256(path: Path) -> str:
    """Fingerprint of a file, to prove a video is unchanged."""
    return hashlib.sha256(path.read_bytes()).hexdigest()
