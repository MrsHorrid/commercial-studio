"""Compare two recordings of the same sound at known anchors. Audio drift test, not lip-sync proof."""

from __future__ import annotations
import argparse, json, math, subprocess
from pathlib import Path
import numpy as np
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from timecheck import check_clock

SR = 12000


def chunk(file, t, d):
    if not file.is_file() or file.suffix.lower() not in (
        ".wav",
        ".aif",
        ".aiff",
        ".flac",
        ".m4a",
        ".mp4",
        ".mov",
        ".mkv",
        ".webm",
        ".mp3",
        ".ogg",
        ".aac",
        ".mxf",
    ):
        raise ValueError("Choose a local recording or film.")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-i",
        str(file.resolve()),
        "-ss",
        f"{t:.10f}",
        "-t",
        f"{d:.10f}",
        "-map",
        "0:a:0",
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-f",
        "f32le",
        "pipe:1",
    ]
    b = subprocess.run(cmd, capture_output=True)
    if b.returncode:
        raise ValueError(b.stderr.decode(errors="replace")[-350:])
    return np.frombuffer(b.stdout, dtype="<f4").astype(np.float64)


def measure(a, b):
    """Normalized correlation per valid lag, with audio template a contained within b."""
    if not (len(b) >= len(a) > 2 and np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        raise ValueError("Not enough valid samples for this comparison.")
    a = a - a.mean()
    n = len(a)
    if np.std(a) < 1e-5:
        raise ValueError("Quiet reference. Choose a sharper event.")
    size = 1 << (len(a) + len(b) - 2).bit_length()
    v = np.fft.irfft(np.fft.rfft(b, size) * np.fft.rfft(a[::-1], size), size)[n - 1 : len(b)]

    def moving(x):
        q = np.cumsum(np.r_[0.0, x])
        return q[n:] - q[:-n]

    variance = np.maximum(0, moving(b * b) - moving(b) ** 2 / n)
    den = np.sqrt(np.dot(a, a) * variance)
    r = np.divide(v, den, out=np.zeros_like(v), where=variance > n * 1e-10)
    lag = int(np.argmax(abs(r)))
    sign = float(r[lag])
    # A repeated section may produce multiple plausible matches.
    alt = np.abs(r)
    alt[max(0, lag - round(0.012 * SR)) : lag + round(0.012 * SR) + 1] = 0
    return lag, sign, float(max(alt, default=0))


def audit(source, render, marks, search=0.15, limit=0.03):
    if not 0 < limit <= search <= 2:
        raise ValueError("Use 0 < tolerance <= search <= 2 seconds.")
    for p in {source, render}:
        check_clock(p)
    results = []
    for x, y, d in marks:
        if (
            not all(math.isfinite(v) for v in (x, y, d))
            or min(x, y) < 0
            or max(x, y) > 86400
            or not 0.08 <= d <= 8
        ):
            raise ValueError(
                "Use nonnegative start times and 0.08 to 8 seconds of matching material."
            )
        start = max(0, y - search)
        a = chunk(source, x, d)
        b = chunk(render, start, d + search + y - start)
        if len(a) < round(SR * d) - 2:
            raise ValueError("Reference ends inside a chosen range.")
        k, r, alt = measure(a, b)
        delta = start + k / SR - y
        if abs(r) < 0.42 or abs(r) - alt < 0.035:
            status = "inconclusive"
        elif r < 0:
            status = "check polarity"
        elif abs(delta) > limit:
            status = "check offset"
        else:
            status = "aligned"
        results.append(
            dict(
                source_s=x,
                expected_s=y,
                offset_ms=round(delta * 1000, 2),
                correlation=round(r, 4),
                other_peak=round(alt, 4),
                status=status,
            )
        )
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("export", type=Path)
    p.add_argument(
        "--pair",
        nargs=3,
        type=float,
        action="append",
        required=True,
        metavar=("SOURCE_S", "EDIT_S", "LENGTH_S"),
    )
    p.add_argument("--search", type=float, default=0.15)
    p.add_argument("--limit", type=float, default=0.03)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    try:
        results = audit(a.reference, a.export, a.pair, a.search, a.limit)
        text = json.dumps(
            dict(
                anchors=results,
                note="Positive is late. Check lips or contact in picture and listen to the joins. Ambiguity requires another anchor.",
            ),
            indent=2,
        )
        if a.out:
            with a.out.open("x", encoding="utf8") as f:
                f.write(text + "\n")
        else:
            print(text)
        return int(any(m["status"] != "aligned" for m in results))
    except (OSError, ValueError, TypeError) as e:
        p.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
