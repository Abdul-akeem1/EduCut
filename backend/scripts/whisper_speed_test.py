"""Time Whisper model sizes on this machine to choose one for EduCut (issue #4).

Usage (from backend/):
    python scripts/whisper_speed_test.py path/to/clip.mp4
    python scripts/whisper_speed_test.py clip.mp4 --models small medium --devices cuda cpu

For each model and device it records how long the model takes to load and to
transcribe the clip. The real-time factor (RTF) is transcription time divided
by clip length: 0.1 means a 5-minute video takes 30 seconds.
"""

import argparse
import gc
import platform
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "app" can be imported when run as a script

from app.cuda_libs import add_cuda_libs  # noqa: E402

add_cuda_libs()

from faster_whisper import WhisperModel  # noqa: E402

# float16 is fastest on NVIDIA GPUs, int8 is the usual choice on a CPU
COMPUTE_TYPE = {"cuda": "float16", "cpu": "int8"}


def run_one(clip: Path, model_size: str, device: str) -> dict:
    start = time.perf_counter()
    model = WhisperModel(model_size, device=device, compute_type=COMPUTE_TYPE[device])
    load_s = time.perf_counter() - start

    start = time.perf_counter()
    segments, info = model.transcribe(str(clip), language="en")
    segments = list(segments)  # transcription runs while the generator is consumed
    transcribe_s = time.perf_counter() - start

    del model
    gc.collect()
    return {
        "model": model_size,
        "device": device,
        "compute_type": COMPUTE_TYPE[device],
        "clip_s": info.duration,
        "load_s": load_s,
        "transcribe_s": transcribe_s,
        "rtf": transcribe_s / info.duration,
        "segments": len(segments),
        "error": None,
    }


def to_markdown(clip: Path, results: list[dict]) -> str:
    lines = [
        f"# Whisper speed test ({date.today().isoformat()})",
        "",
        f"- Clip: `{clip.name}`",
        f"- Machine: {platform.system()} {platform.release()}, Python {platform.python_version()}",
        "- Library: faster-whisper (CTranslate2)",
        "",
        "| Model | Device | Compute type | Clip length (s) | Load (s) | Transcribe (s) | Real-time factor | Segments |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        if r["error"]:
            lines.append(f"| {r['model']} | {r['device']} | {r['compute_type']} | failed: {r['error']} | | | | |")
        else:
            lines.append(
                f"| {r['model']} | {r['device']} | {r['compute_type']} | {r['clip_s']:.1f} | "
                f"{r['load_s']:.1f} | {r['transcribe_s']:.1f} | {r['rtf']:.3f} | {r['segments']} |"
            )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clip", type=Path, help="video or audio file to transcribe")
    parser.add_argument("--models", nargs="+", default=["small", "medium"])
    parser.add_argument("--devices", nargs="+", default=["cuda", "cpu"], choices=["cuda", "cpu"])
    parser.add_argument("--output", type=Path, help="also save the results table to this markdown file")
    args = parser.parse_args()

    if not args.clip.exists():
        parser.error(f"clip not found: {args.clip}")

    results = []
    for model_size in args.models:
        for device in args.devices:
            print(f"Running {model_size} on {device}...", flush=True)
            try:
                results.append(run_one(args.clip, model_size, device))
            except Exception as exc:  # keep going so one failure doesn't lose the other results
                results.append({"model": model_size, "device": device,
                                "compute_type": COMPUTE_TYPE[device], "error": str(exc).splitlines()[0]})

    table = to_markdown(args.clip, results)
    print()
    print(table)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(table, encoding="utf-8")
        print(f"Saved to {args.output}")


if __name__ == "__main__":
    main()
