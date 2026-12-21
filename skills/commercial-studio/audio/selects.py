"""Build sample-aligned edit stems from human selects. No network, inference or automatic take choice."""

from __future__ import annotations
from pathlib import Path
from fractions import Fraction
from math import isfinite
import argparse, csv, json, subprocess, wave
import numpy as np

RATE = 48000


def check(ok, why):
    if not ok:
        raise ValueError(why)


def number(n, low, high, where):
    check(
        type(n) in (int, float) and isfinite(n) and low <= n <= high,
        f"{where} must be between {low} and {high}.",
    )
    return n


def integer(x, low, high, where):
    check(type(x) == int, where + " needs an integer.")
    return number(x, low, high, where)


def amp(db):
    return 10 ** (db / 20)


def db(x):
    return round(float(20 * np.log10(max(x, 1e-6))), 3)


def read_audio(path, start=0, secs=None, highpass=0):
    path = path.resolve(strict=True)
    check(
        path.is_file()
        and path.suffix.lower()
        in {
            ".wav",
            ".flac",
            ".aiff",
            ".aif",
            ".mp3",
            ".m4a",
            ".mov",
            ".mp4",
            ".webm",
            ".ogg",
            ".aac",
            ".mkv",
        },
        "Choose a local media file.",
    )
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-i",
        str(path),
        "-map",
        "0:a:0",
        "-vn",
    ]
    if highpass:
        command += ["-af", "highpass=f=" + str(highpass) + ":p=2"]
    # Output-side seek for accurate decoded samples. Preserve leading consonants at boundaries.
    command += ["-ss", f"{start:.9f}"]
    command += [
        "-t",
        f"{secs if secs is not None else 1200:.9f}",
        "-ac",
        "2",
        "-ar",
        str(RATE),
        "-f",
        "f32le",
        "pipe:1",
    ]
    buf = subprocess.run(command, capture_output=True)
    check(not buf.returncode, "Audio decode failed. " + buf.stderr.decode(errors="replace")[-340:])
    data = np.frombuffer(buf.stdout, dtype="<f4").reshape((-1, 2)).copy()
    check(len(data) > 0 and np.isfinite(data).all(), "Empty or invalid decoded audio.")
    if secs is None:
        check(len(data) < 1200 * RATE, "Scan a shorter local excerpt, under 20 minutes.")
    return data


def save(path, data):
    """Interleaved 24-bit PCM in a WAV container. The mixer applies one common gain first."""
    check(
        data.ndim == 2
        and data.shape[1] == 2
        and np.isfinite(data).all()
        and np.max(abs(data)) <= 1,
        "Bad stem.",
    )
    with path.open("xb") as f, wave.open(f, "wb") as z:
        z.setnchannels(2)
        z.setsampwidth(3)
        z.setframerate(RATE)
        for s in range(0, len(data), RATE):
            # Float-decoded signed PCM uses 2**23 as its scale, including the negative endpoint.
            v = np.clip(np.rint(data[s : s + RATE] * 8388608), -8388608, 8388607).astype("<i4")
            z.writeframesraw(v.view("u1").reshape(-1, 4)[:, :3].copy().tobytes())


def scan(path, out, threshold=-42, join=0.34):
    """Find speech candidates with an energy gate. Edit edges only after listening."""
    a = read_audio(path)
    n = 480
    bounds = []
    levels = np.sqrt(
        np.mean(np.pad(a, ((0, (-len(a)) % n), (0, 0))).reshape(-1, n, 2) ** 2, axis=(1, 2))
    )
    for i in np.flatnonzero(levels > amp(threshold)):
        if not bounds or int(i) - bounds[-1][1] > join * 100:
            bounds.append([int(i), int(i) + 1])
        else:
            bounds[-1][1] = int(i) + 1
    with out.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "candidate",
                "listen_from_s",
                "listen_to_s",
                "first_loud_s",
                "last_loud_end_s",
                "peak_dBFS",
                "heard_words",
                "decision",
            ]
        )
        for k, (a0, b0) in enumerate(bounds):
            w.writerow(
                [
                    k + 1,
                    max(a0 - 14, 0) / 100,
                    round(min((b0 + 22) / 100, len(a) / RATE), 5),
                    a0 / 100,
                    round(min(b0 / 100, len(a) / RATE), 5),
                    db(np.max(abs(a[a0 * n : b0 * n]))),
                    "",
                    "",
                ]
            )
    print(
        len(bounds),
        "energy regions. Listen to the pauses too. Quiet speech and breaths can cross the marks.",
    )
    return bounds


def render(plan, out):
    d = json.loads(plan.read_text(encoding="utf-8-sig"))
    fps = Fraction(str(d["fps"]))
    check(1 <= fps <= 120, "fps must be in 1..120.")
    frames = integer(d["frames"], 1, int(300 * fps), "frames")
    at = lambda f: round(Fraction(RATE * f, 1) / fps)
    total = at(frames)
    clips = d["clips"]
    check(isinstance(clips, list) and 1 <= len(clips) <= 1000, "Provide one to 1000 clips.")
    tracks = {}
    cuts = []
    cues = []
    for i, clip in enumerate(clips, 1):
        kind = clip["track"]
        check(
            kind in ("Voice", "Archive", "Music", "Effects"),
            "Choose Voice, Archive, Music or Effects.",
        )
        if kind not in tracks:
            tracks[kind] = np.zeros((total, 2), np.float32)
        first = integer(clip["at"], 0, frames - 1, "at")
        start = number(clip["in_s"], 0, 86400, "in_s")
        end = number(clip["out_s"], start, 86400, "out_s")
        length = round((end - start) * RATE)
        lo = at(first)
        hi = lo + length
        check(
            5 <= length and hi <= total,
            f"Clip {i} exceeds film or has zero duration. Adjust its source range or destination.",
        )
        hp = number(clip.get("highpass_hz", 0), 0, 150, "highpass_hz")
        path = Path(clip["file"])
        check(
            not path.is_absolute()
            and ".." not in path.parts
            and (plan.parent / path).resolve().is_relative_to(plan.parent.resolve()),
            "Keep sources under the plan folder.",
        )
        a = read_audio(plan.parent / path, start, end - start, hp)
        check(
            len(a) >= length - 1,
            f"Clip {i} missing {length - len(a)} source samples. Check the source duration.",
        )
        if len(a) < length:
            a = np.pad(a, ((0, length - len(a)), (0, 0)))
        a = a[:length]
        fi, fo = [
            round(number(t, 0, 10000, "fade ms") * RATE / 1000)
            for t in clip.get("fade_ms", [7, 12])
        ]
        check(fi + fo <= length, f"Clip {i} fades overlap.")
        if fi:
            a[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi))[:, None] ** 2
        if fo:
            a[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo))[:, None] ** 2
        gain = number(clip.get("db", 0), -90, 30, "db")
        a *= amp(gain)
        if kind in ("Voice", "Archive"):
            for c in cuts:
                if c["track"] in ("Voice", "Archive") and max(lo, c["start_sample"]) < min(
                    hi, c["end_sample"]
                ):
                    check(
                        clip.get("allow_overlap") is True,
                        f"Clip {i} overlaps dialogue. Listen before using allow_overlap.",
                    )
        tracks[kind][lo:hi] += a
        cuts.append(
            dict(
                file=path.as_posix(),
                track=kind,
                source_seconds=[start, end],
                start_sample=lo,
                end_sample=hi,
                at=first,
                db=gain,
            )
        )
        if clip.get("caption"):
            tx = clip["caption"]
            check(
                isinstance(tx, str)
                and tx.strip()
                and "-->" not in tx
                and "\n\n" not in tx
                and "\r" not in tx,
                "Invalid subtitle.",
            )
            end_frame = clip.get("caption_end", min(frames, round(Fraction(hi, RATE) * fps)))
            cues.append((first, integer(end_frame, first + 1, frames, "caption_end"), tx.strip()))
    for name, ride in d.get("rides", {}).items():
        check(
            name in tracks and len(ride) >= 2,
            "Ride needs a present track and two frame/gain pairs.",
        )
        xs, ys = [], []
        for f, level in ride:
            xs.append(at(integer(f, 0, frames, "ride frame")))
            ys.append(number(level, -100, 12, "ride gain"))
        check(all(x < y for x, y in zip(xs, xs[1:])), "Ride frames must increase.")
        for s in range(0, total, RATE):
            tracks[name][s : s + RATE] *= amp(
                np.interp(np.arange(s, min(s + RATE, total)), xs, ys)
            )[:, None]
    mix = sum(tracks.values())
    peak = max(float(np.max(abs(m))) for m in [mix, *tracks.values()])
    check(
        peak > 0 and np.max(abs(mix)) > 0.00001,
        "No audible mix. Inspect the chosen ranges and phase.",
    )
    factor = min(1, amp(number(d.get("ceiling_db", -2), -24, -0.1, "ceiling_db")) / peak)

    def tc(f):
        ms = round(Fraction(f * 1000, 1) / fps)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    cues.sort()
    check(all(q[1] <= t[0] for q, t in zip(cues, cues[1:])), "Overlapping subtitles.")
    report = dict(
        fps=str(fps),
        frames=frames,
        sample_rate=RATE,
        samples=total,
        cuts=cuts,
        common_attenuation_db=db(factor),
        mix_sample_peak_dbfs=db(np.max(abs(mix)) * factor),
        captions=len(cues),
    )
    out.mkdir(parents=True, exist_ok=False)
    for k, item in [*tracks.items(), ("Mix", mix)]:
        save(out / (k + ".wav"), item * factor)
    if cues:
        (out / "captions.srt").write_text(
            "\n\n".join(f"{i + 1}\n{tc(a)} --> {tc(b)}\n{s}" for i, (a, b, s) in enumerate(cues))
            + "\n",
            encoding="utf-8-sig",
        )
    (out / "cuts.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(
        "Aligned stems and Mix.wav",
        total,
        "samples per channel. Peak dBFS",
        report["mix_sample_peak_dbfs"],
    )
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    c = p.add_subparsers(dest="cmd", required=True)
    a = c.add_parser("scan")
    a.add_argument("source", type=Path)
    a.add_argument("csv", type=Path)
    a.add_argument("--threshold", type=float, default=-42)
    a.add_argument("--join", type=float, default=0.34)
    a = c.add_parser("build")
    a.add_argument("plan", type=Path)
    a.add_argument("out", type=Path)
    args = p.parse_args()
    try:
        if args.cmd == "scan":
            scan(
                args.source,
                args.csv,
                number(args.threshold, -90, -1, "threshold"),
                number(args.join, 0, 12, "join"),
            )
        else:
            render(args.plan, args.out)
    except (TypeError, ValueError, KeyError, ZeroDivisionError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
