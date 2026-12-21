"""Turn local, constant-rate video selects and optional WAV cues into a disposable straight cut."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave


def need(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value):
    return type(value) is int and value >= 0


def source(root, key, suffixes):
    need(isinstance(key, str) and bool(key.strip()), "Give each media source a path.")
    path = Path(key)
    need(
        not path.drive and not path.root and ".." not in path.parts,
        "Use paths inside the media folder.",
    )
    path = (root / path).resolve(strict=True)
    need(
        path.is_relative_to(root) and path.is_file() and path.suffix.lower() in suffixes,
        "Check media path " + key,
    )
    return path


def probe(path):
    args = [
        "ffprobe",
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-count_frames",
        "-show_streams",
        "-of",
        "json",
        str(path),
    ]
    streams = json.loads(subprocess.check_output(args))["streams"]
    v = next((q for q in streams if q["codec_type"] == "video"), None)
    need(v is not None, "Expected a video track in " + path.name)
    rate = Fraction(v["avg_frame_rate"])
    need(
        rate == Fraction(v["r_frame_rate"]), "Conform variable-rate media to a constant rate first."
    )
    need(v.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A", None), "Use square pixels.")
    need(
        not any(s.get("rotation", 0) for s in v.get("side_data_list", [])),
        "Bake the rotation into a proxy.",
    )
    return (
        v["width"],
        v["height"],
        rate,
        int(v["nb_read_frames"]),
        any(q["codec_type"] == "audio" for q in streams),
    )


def prepare(plan, root):
    need(
        isinstance(plan, dict) and set(plan) <= {"fps", "video", "audio"},
        "Use fps, video and optional audio.",
    )
    rate = plan.get("fps")
    need(integer(rate) and rate in (24, 25, 30, 48, 50, 60), "Use a whole, supported project rate.")
    pic = plan.get("video")
    cues = plan.get("audio", [])
    need(
        isinstance(pic, list) and 1 <= len(pic) <= 60,
        "Provide 1 to 60 video rows for a short rehearsal.",
    )
    need(isinstance(cues, list) and len(cues) <= 64, "Use up to 64 audio rows.")
    paths = []
    graph = []
    width = height = 0
    scan = {}
    count = 0
    notes = []
    for i, row in enumerate(pic):
        need(isinstance(row, list) and len(row) == 3, f"Video row {i + 1} needs [file, in, out].")
        file, a, b = row
        need(integer(a) and integer(b) and a < b, f"Check frame range on video row {i + 1}.")
        path = source(root, file, (".mp4", ".mov", ".mkv"))
        if path not in scan:
            scan[path] = probe(path)
        w, h, fps, n, _ = scan[path]
        if not width:
            width, height = w, h
        need(
            (w, h, fps) == (width, height, rate) and not w % 2 and not h % 2,
            "Match size, orientation, square pixels and fps on " + file,
        )
        need(b <= n, f"{file} ends at {n} exclusive, requested {b}.")
        graph.append(
            f"[{i}:v:0]trim=start_frame={a}:end_frame={b},settb=1/{rate},setpts=N,format=yuv420p,setsar=1[v{i}]"
        )
        paths.append(path)
        notes.append(f"{count:>5}..{count + b - a:<5}   {file}   {a}..{b}")
        count += b - a
    graph.append(
        "".join(f"[v{i}]" for i in range(len(pic)))
        + f"concat=n={len(pic)}:v=1:a=0,settb=1/{rate},setpts=N[v]"
    )
    # Frame-accurate WAV trims, including independent pre-laps and tails.
    spf = 48000 // rate
    for i, row in enumerate(cues):
        need(
            isinstance(row, list) and len(row) == 5,
            f"Audio row {i + 1} needs [file, in, out, place, dB].",
        )
        file, a, b, place, db = row
        need(
            all(integer(v) for v in [a, b, place]) and a < b and place + b - a <= count,
            f"Check range or timeline placement on audio row {i + 1}.",
        )
        need(
            type(db) in (int, float) and math.isfinite(db) and -96 <= db <= 12,
            "Gain must be between -96 and +12 dB.",
        )
        path = source(root, file, (".wav",))
        with wave.open(str(path), "rb") as w:
            need(
                w.getframerate() == 48000
                and w.getnchannels() in (1, 2)
                and w.getcomptype() == "NONE",
                "Use 48 kHz mono or stereo PCM WAV.",
            )
            need(b * spf <= w.getnframes(), "Source audio too short for " + file)
        # Five-millisecond edge fades prevent clicks. Audition clipped consonants separately.
        graph.append(
            f"[{len(paths)}:a:0]atrim=start_sample={a * spf}:end_sample={b * spf},asetpts=PTS-STARTPTS,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo,volume={db}dB,afade=t=in:ss=0:ns=240,"
            f"afade=t=out:ss={(b - a) * spf - 240}:ns=240,adelay={place * spf}S:all=1[a{i}]"
        )
        paths.append(path)
    if cues:
        graph.append(
            "".join(f"[a{i}]" for i in range(len(cues)))
            + f"amix=inputs={len(cues)}:duration=longest:normalize=0:dropout_transition=0,"
            f"apad=whole_len={count * spf},alimiter=limit=0.88:level=0:latency=1,atrim=end_sample={count * spf},asetpts=N/SR/TB[a]"
        )
    return paths, graph, notes, (width, height, Fraction(rate), count, bool(cues))


def make(plan, root, dest=None):
    paths, graph, notes, expect = prepare(plan, root)
    w, h, rate, count, sound = expect
    print("Output frames      Source frames, out exclusive")
    print("\n".join(notes))
    print(
        f"{count} frames at {rate} fps, {float(count / rate):.3f} seconds,",
        "WAV mix" if sound else "silent",
    )
    if dest is None:
        return
    dest = dest.absolute()
    need(
        dest.suffix.lower() == ".mp4" and dest.parent.is_dir() and not dest.exists(),
        "Choose a new .mp4 in an existing folder.",
    )
    args = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror"]
    for path in paths:
        args += ["-protocol_whitelist", "file", "-threads", "2", "-i", str(path)]
    args += [
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[v]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-r",
        str(rate),
    ]
    if sound:
        args += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        args += ["-an"]
    args += ["-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "+faststart"]
    with tempfile.TemporaryDirectory() as tmp:
        cut = Path(tmp) / "cut.mp4"
        subprocess.run(args + [str(cut)], check=True)
        actual = probe(cut)
        need(actual == expect, f"Rehearsal differs from plan. Decoded {actual}, expected {expect}.")
        with cut.open("rb") as original, dest.open("xb") as output:
            shutil.copyfileobj(original, output)
    print("Watch", dest.name, "at speed, then test a different choice.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "plan", type=Path, help="UTF-8 JSON. Frames count from zero. Out points are exclusive."
    )
    p.add_argument(
        "media", type=Path, help="Local proxy directory. Embedded clip sound is ignored."
    )
    p.add_argument("--out", type=Path, help="New .mp4. Omit to inspect only.")
    a = p.parse_args()
    try:
        make(
            json.loads(a.plan.read_text(encoding="utf-8-sig")), a.media.resolve(strict=True), a.out
        )
    except (
        ValueError,
        KeyError,
        ZeroDivisionError,
        OSError,
        EOFError,
        wave.Error,
        subprocess.SubprocessError,
    ) as e:
        print("Cannot rehearse.", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
