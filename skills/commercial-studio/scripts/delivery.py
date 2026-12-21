"""Check a short local MP4, optionally writing a portable HTML player and JSON report."""
import argparse
import base64
from fractions import Fraction
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

import numpy as np

from paper import captions
from timecheck import check_clock
from study import get, command

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "player.html"


def runs(flags, minimum):
    """Return half-open spans of consecutive flags, in frame indices."""
    edges = np.flatnonzero(np.diff(np.r_[False, flags, False].astype("i1")))
    return [[int(a), int(b)] for a, b in edges.reshape((-1, 2)) if b-a >= minimum]


def probe(movie):
    if not movie.is_file() or movie.suffix.lower() != ".mp4":
        raise ValueError("Choose an existing local MP4.")
    meta = json.loads(get(["ffprobe", "-v", "error", "-of", "json", "-show_streams",
                           "-show_format", str(movie.resolve())]))
    streams = meta.get("streams", [])
    pictures = [s for s in streams if s["codec_type"] == "video"
                and not s.get("disposition", {}).get("attached_pic")]
    sounds = [s for s in streams if s["codec_type"] == "audio"]
    if len(pictures) != 1 or len(sounds) > 1:
        raise ValueError("Use an MP4 with one picture track and at most one audio track.")
    v = pictures[0]
    if v.get("sample_aspect_ratio", "1:1") not in ("1:1", "0:1", "N/A") or any(
            int(d.get("rotation", 0)) % 360 for d in v.get("side_data_list", [])):
        raise ValueError("Bake in the orientation and use square pixels before delivery.")
    duration = float(v.get("duration", meta["format"].get("duration", 0)))
    rate = Fraction(v.get("avg_frame_rate", "0"))
    if not (0 < duration <= 300.001 and 1 <= rate <= 120):
        raise ValueError("Use a film up to five minutes long at 1–120 fps.")
    return v, sounds[0] if sounds else None, rate, duration


def pictures(movie, v, rate, duration, expect_frames, fps, size):
    stream = str(v["index"])
    w, h = v["width"], v["height"]
    if size and size.lower() != f"{w}x{h}":
        raise ValueError(f"Unexpected dimensions. Found {w}x{h}.")
    if fps is not None and abs(float(rate-fps)) > .0001:
        raise ValueError(f"Unexpected rate. Found {rate} fps.")
    raw = get(command(movie) + ["-map", "0:"+stream, "-an", "-t", "301", "-vf",
                                "scale=64:36:flags=area,format=gray", "-fps_mode", "passthrough",
                                "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1"])
    thumb = np.frombuffer(raw, np.uint8).reshape((-1, 64*36))
    n = len(thumb)
    if n < 2 or (expect_frames is not None and n != expect_frames):
        raise ValueError(f"Unexpected picture count. Decoded {n} frames.")
    if abs(n/float(rate)-duration) > .002:
        raise ValueError("Decoded frame count, duration and rate disagree.")
    stamps = json.loads(get(["ffprobe", "-v", "error", "-of", "json", "-select_streams",
                             stream, "-show_entries", "packet=pts_time", str(movie.resolve())]))
    pts = sorted(float(p["pts_time"]) for p in stamps["packets"])
    tolerance = max(.0001, min(.00105, float(Fraction(v["time_base"]))*1.1))
    if len(pts) != n or any(abs(t-i/float(rate)) > tolerance for i,t in enumerate(pts)):
        raise ValueError("Use a constant-rate export starting at zero. Check packet timestamps.")
    dark = thumb.max(axis=1) <= 8
    white = thumb.min(axis=1) >= 247
    if np.all(dark | white):
        raise ValueError("Only black or white frames were detected. Inspect the render.")
    repeated = np.zeros(n, dtype=bool)
    for i in range(1, n, 512):
        block = thumb[i-1:i+512].astype(np.int16)
        repeated[i:i+512] = np.abs(np.diff(block, axis=0)).mean(axis=1) < .08
    still = runs(repeated, max(1, round(.75*float(rate))-1))
    return dict(width=w, height=h, frames=n, fps=str(rate), seconds=duration,
                codec=v["codec_name"], pixel_format=v.get("pix_fmt", "unknown"),
                dark=runs(dark, 1), white=runs(white, 1),
                little_change=[[a-1, b] for a, b in still])


def audio(movie, a, rate, duration, allow_silent):
    if not a:
        if not allow_silent:
            raise ValueError("Missing audio. Use --allow-silent for an intentionally silent film.")
        return None
    clock_error = check_clock(movie)
    begin = float(a.get("start_time", 0))
    wav = get(command(movie) + ["-map", f"0:{a['index']}", "-vn", "-t", "301",
                                "-ar", "16000", "-ac", "2", "-f", "f32le", "pipe:1"])
    x = np.frombuffer(wav, "<f4").reshape(-1, 2)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError("Missing or nonfinite sound samples.")
    peak = float(np.max(np.abs(x)))
    if peak < .0001 and not allow_silent:
        raise ValueError("Audio appears silent. Check mute states and the export mix.")
    tolerance = max(.06, 1/float(rate))
    decoded = len(x)/16000
    whole = float(a.get("duration", decoded))
    if any(abs(t) > tolerance for t in (begin, begin+whole-duration, begin+decoded-duration)):
        raise ValueError(f"Picture and sound lengths disagree. Audio starts at {begin:g}s and decodes to {decoded:g}s.")
    return dict(codec=a["codec_name"], channels=a["channels"], sample_rate=int(a["sample_rate"]),
                start=begin, seconds=whole, decoded_seconds=decoded, max_clock_error_ms=clock_error,
                signal_detected=peak >= .0001)


def read_cues(srt, duration):
    if not srt:
        return []
    cues = captions(srt.read_text(encoding="utf-8-sig"))
    if not cues or any(end > round(duration*1000)+1 or (i and start < cues[i-1][1])
                       for i, (start, end, _) in enumerate(cues)):
        raise ValueError("Use nonoverlapping captions inside the film.")
    return [[a/1000, b/1000, text] for a,b,text in cues]


def player(movie, title, report, cues, poster):
    v = report["picture"]
    w, h, rate = v["width"], v["height"], float(Fraction(v["fps"]))
    fields = dict(TITLE=escape(title), FILM=quote(movie.name, safe=""), COUNT=str(v["frames"]),
                  POSTER="data:image/jpeg;base64," + base64.b64encode(poster).decode("ascii"),
                  W=str(w), H=str(h), RATIO=str(w/h), FPS=str(rate), RATE=f"{rate:.3f}".rstrip("0").rstrip("."),
                  TIMING=str(v["seconds"]), CUES=json.dumps(cues, ensure_ascii=True).replace("<", r"\u003c"))
    return re.sub(r"__([A-Z]+)__", lambda m: fields[m[1]], TEMPLATE.read_text(encoding="utf8"))


def fresh(path, value):
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("--fps", type=Fraction, help="Exact rate such as 30 or 24000/1001")
    parser.add_argument("--expect-frames", type=int)
    parser.add_argument("--size", help="Width x height, e.g. 1920x1080")
    parser.add_argument("--allow-silent", action="store_true")
    parser.add_argument("--srt", type=Path)
    parser.add_argument("--player", type=Path, help="New .html path in the movie folder")
    parser.add_argument("--title")
    parser.add_argument("--report", type=Path, help="New .json path")
    args = parser.parse_args(argv)
    try:
        movie = args.movie.resolve()
        for path, suffix in ((args.player, ".html"), (args.report, ".json")):
            if path and (path.exists() or path.is_symlink() or path.suffix.lower()!=suffix
                         or not path.parent.is_dir()):
                raise ValueError(f"Choose a new {suffix} filename in an existing directory.")
        if args.player and args.player.parent.resolve() != movie.parent:
            raise ValueError("Write the player beside the MP4 for a portable relative link.")
        v, a, rate, length = probe(movie)
        visual = pictures(movie, v, rate, length, args.expect_frames, args.fps, args.size)
        sound = audio(movie, a, rate, length, args.allow_silent)
        cues = read_cues(args.srt, length)
        notes = []
        if v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p" or (a and a["codec_name"] != "aac"):
            notes.append("For broad browser support try H.264 yuv420p with AAC.")
        if visual["dark"] or visual["white"] or visual["little_change"]:
            notes.append("Inspect flagged spans [first frame, first excluded). Fades and holds can be intentional.")
        report = dict(file=movie.name, picture=visual, sound=sound, caption_count=len(cues),
                      review=notes, status="Decoded. Verify by watching and listening in the target player.")
        if args.player:
            poster = get(command(movie) + ["-map", f"0:{v['index']}", "-frames:v", "1",
                                          "-vf", "scale=w='min(1280,iw)':h='min(1280,ih)':force_original_aspect_ratio=decrease",
                                          "-q:v", "2", "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"])
            if not poster.startswith(b"\xff\xd8"):
                raise ValueError("Could not make the first-frame poster.")
            fresh(args.player, player(movie, args.title or movie.stem, report, cues, poster))
        message = json.dumps(report, ensure_ascii=True, indent=2)
        if args.report:
            fresh(args.report, message+"\n")
        print(message)
        return 0
    except (ValueError, OSError, KeyError, ZeroDivisionError, TypeError) as exc:
        print("Delivery check failed.", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
