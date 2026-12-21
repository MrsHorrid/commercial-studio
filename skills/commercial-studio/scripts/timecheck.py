"""Compare decoded audio timestamps to the actual sample clock in a short MP4 or MOV."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess


def continuity(frames, rate, tolerance=0.002):
    """Allow container rounding. Refuse gaps or collapsed packet timing before measuring edits."""
    if not frames or rate <= 0:
        raise ValueError("Cannot verify audio timestamps. Inspect the audio stream.")
    first = float(frames[0]["best_effort_timestamp_time"])
    elapsed = 0
    worst = 0.0
    for i, row in enumerate(frames):
        t = float(row["best_effort_timestamp_time"])
        diff = abs(t - first - elapsed / rate)
        if diff > tolerance:
            raise ValueError(
                f"Audio timestamps diverge from the sample clock at decoded audio block {i} "
                f"({1000 * diff:.2f} ms). Check the original and the mux before moving the sound. "
                "For continuous edited audio, print a time-aligned PCM master and encode from that file."
            )
        elapsed += int(row["nb_samples"])
        worst = max(worst, diff)
    return round(worst * 1000, 4)


def check_clock(file: Path):
    """Check the first 301 seconds. The studio delivery checker is for films up to five minutes."""
    if file.suffix.lower() not in (".mp4", ".m4a", ".m4v", ".mov"):
        return None
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-select_streams",
        "a:0",
        "-show_frames",
        "-show_entries",
        "frame=best_effort_timestamp_time,nb_samples:stream=sample_rate",
        "-read_intervals",
        "%+301",
        "-of",
        "json",
        str(file.resolve(strict=True)),
    ]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode:
        raise ValueError(
            "Failed to read the audio clock. " + p.stderr.decode(errors="replace")[-250:]
        )
    try:
        data = json.loads(p.stdout)
        return continuity(data["frames"], int(data["streams"][0]["sample_rate"]))
    except (IndexError, KeyError, TypeError) as exc:
        raise ValueError("No usable timestamps for the first audio stream.") from exc
