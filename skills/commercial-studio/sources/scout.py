"""Inspect an authorized local clip, audition a crop or prepare a handled edit plate. No downloads."""

from __future__ import annotations
import argparse, hashlib, tempfile, bisect, json, math, subprocess, sys
from fractions import Fraction
from pathlib import Path


def need(ok, why):
    if not ok:
        raise ValueError(why)


def run(cmd):
    x = subprocess.run(cmd, capture_output=True)
    need(not x.returncode, x.stderr.decode(errors="replace")[-420:] or "Media tool failed.")
    return x.stdout


def fingerprint(p):
    h = hashlib.sha256()
    with p.open("rb") as fd:
        for chunk in iter(lambda: fd.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(p):
    p = p.resolve(strict=True)
    need(
        p.is_file()
        and p.suffix.lower()
        in {
            ".mp4",
            ".mov",
            ".m4v",
            ".webm",
            ".mxf",
            ".mkv",
            ".avi",
            ".mpg",
            ".mts",
            ".wav",
            ".m4a",
            ".flac",
            ".mp3",
            ".aac",
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".tif",
            ".tiff",
        },
        "Expected a local media input.",
    )
    d = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-show_entries",
                "stream=index,codec_type,codec_name,pix_fmt,field_order,color_space,color_range,color_transfer,color_primaries,bits_per_raw_sample,avg_frame_rate,r_frame_rate,time_base,start_time,duration,nb_frames,width,height,sample_aspect_ratio,sample_rate,channels:stream_side_data=rotation:stream_disposition=attached_pic:format=duration,start_time",
                "-of",
                "json",
                str(p),
            ]
        )
    )
    v = next(
        (
            s
            for s in d["streams"]
            if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    return dict(
        file=p.name,
        start_seconds=float(d.get("format", {}).get("start_time") or 0),
        seconds=float(d.get("format", {}).get("duration") or (v or {}).get("duration") or 0),
        video=v,
        audio=a,
    )


def ff(p):
    return [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-i",
        str(p.resolve(strict=True)),
    ]


def clock(n):
    return str(round(n, 9))


def writer(p, d):
    with p.open("x", encoding="utf-8") as h:
        json.dump(d, h, indent=2, ensure_ascii=False)


def exact_frames(p, data, times):
    """Map playhead moments to the most recent visible decoded frame, including variable cadence."""
    from PIL import Image

    stream = str(data["video"]["index"])
    start = data["start_seconds"]
    output = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-select_streams",
                stream,
                "-read_intervals",
                "%+" + clock(max(times) + 2),
                "-show_frames",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                str(p.resolve()),
            ]
        )
    )
    frames = output.get("frames", [])
    need(
        frames and all("best_effort_timestamp_time" in f for f in frames),
        "No usable presentation timestamps. Inspect the original file.",
    )
    pts = [float(f["best_effort_timestamp_time"]) for f in frames]
    need(
        all(math.isfinite(t) for t in pts) and all(a <= b for a, b in zip(pts, pts[1:])),
        "Non-monotone source timestamps. Inspect discontinuities before sampling.",
    )
    indices = [bisect.bisect_right(pts, start + t + 0.0000005) - 1 for t in times]
    need(
        min(indices) >= 0, "Requested sample precedes the first video frame. Choose a later range."
    )
    unique = sorted(set(indices))
    vf = (
        "select='"
        + "+".join("eq(n," + str(i) + ")" for i in unique)
        + "',scale=1280:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"
    )
    with tempfile.TemporaryDirectory(prefix="studio-frames-") as td:
        run(
            ff(p)
            + [
                "-map",
                "0:" + stream,
                "-vf",
                vf,
                "-fps_mode",
                "passthrough",
                "-frames:v",
                str(len(unique)),
                "-start_number",
                "0",
                str(Path(td) / "%05d.png"),
            ]
        )
        decoded = {}
        for k, i in enumerate(unique):
            with Image.open(Path(td) / f"{k:05d}.png") as im:
                decoded[i] = im.convert("RGB")
    return [(i, pts[i], decoded[i]) for i in indices]


def sheet(p, out, start, stop, count, aim, target):
    """Samples refer to the decoded presentation timeline. A sheet is a way to find viewing ranges."""
    from PIL import Image, ImageDraw, ImageFont

    data = probe(p)
    v = data["video"]
    need(
        v and 1 <= count <= 24 and 0 <= start < stop and math.isfinite(stop),
        "Give a positive video interval and 1..24 samples.",
    )
    need(
        not data["seconds"] or stop <= data["seconds"] + 0.001, "Stop exceeds the source duration."
    )
    need(
        out.suffix.lower() == ".png" and not out.exists() and not out.with_suffix(".json").exists(),
        "Choose a new output.png with a free .json sibling.",
    )
    need(
        v.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A", "0:1"),
        "Normalize non-square pixels before measuring crops.",
    )
    need(
        all(0 <= x <= 1 for x in aim + target) and len(aim) == 2 and len(target) == 2,
        "Use normalized x y pairs.",
    )
    rows = math.ceil(count / 2)
    result = Image.new("RGB", (1240, rows * 381), "#0c141b")
    pen = ImageDraw.Draw(result)
    data["samples"] = []
    data["aim"] = aim
    data["target"] = target
    times = [start + (stop - start) * (k + 0.5) / count for k in range(count)]
    samples = exact_frames(p, data, times)
    for k, (i, pts, im) in enumerate(samples):
        t = times[k]
        w, h = im.size
        tw = min(w, h * 9 / 16)
        th = tw * 16 / 9
        l = max(0, min(w - tw, aim[0] * w - target[0] * tw))
        top = max(0, min(h - th, aim[1] * h - target[1] * th))
        crop = (l, top, l + tw, top + th)
        box = [round(v0 / d, 6) for v0, d in zip(crop, (w, h, w, h))]
        src = im.copy()
        src.thumbnail((386, 291))
        x = (k % 2) * 620 + 12
        y = (k // 2) * 381 + 10
        dx = x + (386 - src.width) // 2
        dy = y + (320 - src.height) // 2
        result.paste(src, (dx, dy))
        pen.rectangle(
            [
                dx + box[0] * src.width,
                dy + box[1] * src.height,
                dx + box[2] * src.width,
                dy + box[3] * src.height,
            ],
            outline="#FF9A45",
            width=2,
        )
        result.paste(
            im.crop(tuple(round(q) for q in crop)).resize((198, 352), Image.Resampling.LANCZOS),
            (x + 401, y),
        )
        pen.text(
            (x, y + 332),
            f"F{i}    PTS {pts:.6f}    requested {t:.4f}s",
            font=ImageFont.load_default(size=15),
            fill="#fff8dd",
        )
        data["samples"].append(
            {
                "requested_seconds": round(t, 7),
                "display_frame": i,
                "pts_seconds": pts,
                "relative_frame_start_s": round(pts - data["start_seconds"], 7),
                "display_box_ltrb_normalized": box,
            }
        )
    result.save(out)
    writer(out.with_suffix(".json"), data)
    print("Compare original and portrait. Play shortlisted ranges with sound before choosing.")


def plate(src, out, start, stop, rate, handles, sound):
    data = probe(src)
    v = data["video"]
    fps = Fraction(rate)
    need(
        v and 1 <= fps <= 120 and 0 <= start < stop and stop - start <= 300 and 0 <= handles <= 240,
        "Give a video range up to 300 s, rate 1..120 and 0..240 handle frames.",
    )
    need(not sound or data["audio"], "Requested sync sound but no audio stream.")
    need(
        out.suffix.lower() == ".mov" and not out.exists() and not out.with_suffix(".json").exists(),
        "Use a new .mov and a free .json sibling.",
    )
    need(
        data["seconds"] > 0 and stop <= data["seconds"] + 0.00001,
        "Source duration is unknown or too short. Inspect it first.",
    )
    # Anchor the edit to a frame in the conformed output. Preserve the same input timeline for sound.
    head = min(handles, math.floor(start * fps + 1e-7))
    use = round((stop - start) * fps)
    need(use > 0, "Range is shorter than one output frame.")
    tail = min(handles, math.floor((data["seconds"] - start) * fps + 1e-6) - use)
    need(tail >= 0, "Source lacks a complete last output frame.")
    lo = start - float(head / fps)
    n = head + use + tail
    duration = float(n / fps)
    need(
        v.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A", "0:1"), "Normalize pixel shape first."
    )
    # Conform on the shared timeline. Pad to an even size. Do not stretch the source into portrait.
    cmd = ff(src) + [
        "-ss",
        clock(max(0, lo)),
        "-t",
        clock(duration),
        "-map",
        "0:" + str(v["index"]),
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        f"fps={fps},pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv422p10le",
        "-c:v",
        "prores_ks",
        "-profile:v",
        "2",
    ]
    if sound:
        cmd += ["-map", "0:" + str(data["audio"]["index"]), "-c:a", "pcm_s24le", "-ar", "48000"]
    else:
        cmd += ["-an"]
    run(cmd + [str(out)])
    q = probe(out)
    nov = q["video"]
    data.update(
        output=out.name,
        input_sha256=fingerprint(src),
        requested_seconds=[start, stop],
        output_fps=str(fps),
        source_start_s=round(max(0, lo), 8),
        head=head,
        tail=tail,
        select=[head, head + use],
        total_frames=n,
        conformed=q,
    )
    writer(out.with_suffix(".json"), data)
    need(
        nov and int(nov.get("nb_frames", 0)) == n and Fraction(nov["avg_frame_rate"]) == fps,
        "Conform changed the expected frame count or rate. Inspect the report, set a new range, and write a fresh version.",
    )
    if sound:
        a = q["audio"]
        need(
            a and abs(float(a.get("duration", 0)) - duration) < max(0.06, 1 / float(fps)),
            "Audio length differs. Check the leading and trailing sound.",
        )
        need(
            abs(float(a.get("start_time", 0)) - float(nov.get("start_time", 0)))
            < max(0.04, 1 / float(fps)),
            "Audio onset is offset. Inspect stream starts before use.",
        )
    print(
        "Use frames",
        head,
        "through",
        head + use - 1,
        "inclusive. Check the original against this plate for sync, color and cadence.",
    )


def ledger(path, public=False):
    items = json.loads(path.read_text(encoding="utf-8-sig"))
    need(isinstance(items, list) and items, "Supply a nonempty list of source records.")
    seen = set()
    issues = []
    for i, x in enumerate(items):
        k = x.get("id")
        need(
            isinstance(k, str) and k.strip() and k not in seen,
            "Unique id required at row " + str(i + 1),
        )
        seen.add(k)

        def issue(t):
            issues.append(k + " | " + t)

        for field in ("origin", "credit", "use", "observation", "limit", "rights"):
            if not isinstance(x.get(field), str) or not x[field].strip():
                issue("Add " + field + ".")
        if x.get("use") not in ["quote", "record", "context", "illustration", "artwork", "sound"]:
            issue("Unknown use.")
        if x.get("rights") not in ("own", "permission", "licensed", "private-review", "unknown"):
            issue("Record rights status.")
        if public and (
            x.get("rights") not in ("own", "permission", "licensed") or not x.get("basis")
        ):
            issue("No documented public-use basis.")
        if x.get("use") in ("quote", "record") and not x.get("locator"):
            issue("Add timecode, printed page or exact source locator.")
        if x.get("use") == "quote" and not all(
            x.get(a) for a in ("words", "speaker", "before", "after", "compared_to_audio")
        ):
            issue("Check speaker, words, context on both sides and the original audio.")
        if x.get("use") == "quote" and x.get("compared_to_audio") is not True:
            issue("Audio comparison must be explicitly recorded as true.")
        if x.get("use") in ("context", "illustration") and x.get("proves"):
            issue("This shot supplies context. Tie the claim to primary evidence instead.")
        rel = x.get("file")
        if rel:
            f = path.parent / rel
            if (
                not f.is_file()
                or Path(rel).is_absolute()
                or not f.resolve().is_relative_to(path.parent.resolve())
            ):
                issue("Use an existing local file inside this job.")
            elif x.get("sha256") and x["sha256"] != fingerprint(f):
                issue("Changed source file. Recheck the select.")
        elif x.get("used_in_cut"):
            issue("Missing local source for a placed asset.")
    print(
        json.dumps(
            {
                "issues": issues,
                "scope": "Completeness check only. Confirm dates, accuracy, context and permissions with the underlying records.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return int(bool(issues))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="task", required=True)
    for name in ["probe", "sheet", "plate", "ledger"]:
        z = sub.add_parser(name)
        z.add_argument("input", type=Path)
        if name in ("sheet", "plate"):
            z.add_argument("out", type=Path)
            z.add_argument("--start", type=float, required=True)
            z.add_argument("--stop", type=float, required=True)
        if name == "sheet":
            z.add_argument("--count", type=int, default=6)
            z.add_argument("--aim", type=float, nargs=2, default=[0.5, 0.5])
            z.add_argument("--target", type=float, nargs=2, default=[0.5, 0.5])
        if name == "plate":
            z.add_argument("--fps", default="25")
            z.add_argument("--handles", type=int, default=10)
            z.add_argument("--audio", action="store_true")
        if name == "ledger":
            z.add_argument("--public", action="store_true")
    a = p.parse_args()
    try:
        if a.task == "sheet":
            sheet(a.input, a.out, a.start, a.stop, a.count, a.aim, a.target)
        if a.task == "probe":
            print(json.dumps(probe(a.input), indent=2, ensure_ascii=False))
        if a.task == "plate":
            plate(a.input, a.out, a.start, a.stop, a.fps, a.handles, a.audio)
        if a.task == "ledger":
            return ledger(a.input, a.public)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, ImportError) as e:
        p.error(str(e))


if __name__ == "__main__":
    sys.exit(main())
