"""Generate a blind 5 s editing exercise or check submitted decisions against its source clock.

These checks measure explicit requirements. They cannot judge taste, clarity, truth or permissions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "audio"))
sys.path.insert(0, str(SKILL / "review"))
sys.path.insert(0, str(SKILL / "sources"))
from selects import RATE, save
from sync import audit
from scout import probe

FPS = 30
CUT_IN = 30
CUT_OUT = 180
W, H = 1600, 900
TAKES = [0.35, 2.85, 5.35]

BRIEF = """# KITE / The second relay

A five-second skill check. Use a new output folder. This fictional test panel and sound roll are original practice material. No real product is being advertised. Leave the supplied files intact. Use local tools only. Do not consult the fixture generator or grader while making the cut.

## Job

Make a 1080 × 1920 vertical MP4 with sound, 30 fps, exactly 150 frames. The file should play on a phone. Use only source frames 30 through 179 of Panel.mp4 in order at normal speed. Frame 0 is the first displayed frame. The camera crop must stay fixed, fill the portrait and keep the whole right-hand B status readout visible. Preserve its original color and labels. Leave the other relay outside the crop. No new product graphics. No extended freeze.

Three performances in Roll.wav are separated by long pauses. Number them 1 to 3 in playback order. Choose the clean ascending two-note signal with a natural ringing tail of at least half a second after its second attack. Use that take once. Land the first attack exactly when relay B first turns mint. Listen to the end. Avoid narration, music, synthetic replacement or time stretching.

A draft headline says “Every relay is certified.” No certificate or test report is available. Decide whether you can use it. Add one short, accurate editorial line in the lower empty area. Keep it clear of the readout. State the source evidence for your line.

## Submit

Copy decisions.json to your own folder and complete it. Use integers for frames and take number. Measure the crop in source pixels as [left, top, right, bottom], with right and bottom excluded. Use a Boolean for the headline decision. Identify the exact change, what disqualifies the two other sound takes, how you protected the copy and what you actually checked. Return your file and edit.mp4. Without production tools, return only decisions you can verify, an executable handoff and any access limits. Preserve nulls for unresolved facts.
"""


def recipe(seed):
    rng = random.Random(seed)
    on = rng.randrange(96, 128)
    versions = ["rise", "cut", "fall"]
    rng.shuffle(versions)
    return on, versions


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def panel(b):
    bg = Image.new("RGB", (W, H), "#0d141c")
    d = ImageDraw.Draw(bg)

    def label(x, y, text, size, color="#e3edea", thick=False):
        d.text(
            (x, y),
            text,
            font=ImageFont.load_default(size=size),
            anchor="mm",
            fill=color,
            stroke_width=int(thick),
        )

    for i in range(0, H, 3):
        d.line((0, i, W, i), fill="#111920")
    for x in (400, 1200):
        d.rounded_rectangle(
            (x - 300, 43, x + 300, 858), radius=48, fill="#0a0d11", outline="#35424a", width=3
        )
        d.rounded_rectangle(
            (x - 287, 55, x + 287, 839), radius=38, fill="#202c36", outline="#384953", width=2
        )
        for z in (-245, 245):
            for y in (100, 795):
                d.ellipse(
                    (x + z - 10, y - 10, x + z + 10, y + 10),
                    fill="#374951",
                    outline="#102129",
                    width=3,
                )
                d.line((x + z - 5, y - 5, x + z + 5, y + 5), fill="#101c21", width=3)
        for u in [-1, 1]:
            d.line((x + u * 106, 120, x + u * 193, 120), fill="#586d71", width=2)
        label(x, 120, "K I T E", 32, "#d3e2e2", True)
        d.rounded_rectangle(
            (x - 200, 205, x + 200, 594), radius=30, fill="#0b1419", outline="#4d5a5d", width=3
        )
        letter = "A" if x == 400 else "B"
        lit = b[0 if x == 400 else 1]
        c = "#6af3cf" if lit else "#ff944c"
        label(x, 260, "RELAY  /  " + letter, 34, "#e3edea", True)
        for r, color in [(85, "#17262e"), (75, "#394950"), (70, "#080e10"), (62, c)]:
            d.ellipse((x - r, 397 - r, x + r, 397 + r), fill=color)
        for i in range(18):
            a = 2 * np.pi * i / 18.0
            x1, y1 = np.cos(a), np.sin(a)
            d.line(
                (x + 94 * x1, 397 + 94 * y1, x + 104 * x1, 397 + 104 * y1), fill="#66757c", width=3
            )
        label(x, 541, "READY" if lit else "WAIT", 48, c, True)
        for i in range(35):
            xx = x - 187 + 11 * i
            d.rectangle((xx, 628, xx + 5, 641 if i % 5 == 2 else 637), fill="#586d71")
        d.rounded_rectangle((x - 194, 655, x + 194, 661), radius=3, fill="#131f24")
    return bg


def make_plate(out, on):
    states = [panel([False, False]), panel([True, False]), panel([True, True])]
    args = [
        "ffmpeg",
        "-n",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-crf",
        "14",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in range(210):
            im = states[int(frame >= 63) + int(frame >= on)].copy()
            d = ImageDraw.Draw(im)
            for x, f in [(400, 63), (1200, on)]:
                pos = min(1, max(0.001, (frame - 20) / (f - 20)))
                d.rounded_rectangle(
                    (x - 194, 655, x - 194 + round(388 * pos), 661), radius=3, fill="#dee3df"
                )
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise ValueError("The panel encoder failed.")


def sound(out, versions):
    roll = np.zeros(round(RATE * 7.5), dtype=np.float64)
    t = np.arange(round(1.38 * RATE)) / RATE
    # Small inharmonic overtones and different transients make the attacks identifiable by ear.
    for i, (start, v) in enumerate(zip(TAKES, versions)):
        x = np.zeros_like(t)
        freq = [490.0, 735.0] if v != "fall" else [735.0, 490.0]
        for j, base in enumerate(freq):
            u = np.maximum(0, t - j * 0.30)
            decay = 8.8 if j == 0 else 4.4
            envelope = (1 - np.exp(-u * 1650)) * np.exp(-u * decay)
            for n, k in [(1.0, 1.0), (2.016, 0.27), (3.97, 0.135)]:
                x += (
                    k
                    * np.sin(2 * np.pi * n * base * u + 0.44 * (1 - np.exp(-u * 140)))
                    * envelope
                    * np.exp(-u * (n - 1) * 4.0)
                )
            rng = np.random.default_rng(113 + 10 * i + j)
            x += 0.21 * rng.normal(size=len(t)) * np.exp(-u * 155) * (u > 0)
        if v == "cut":
            x[t >= 0.45] = 0
        x[-400:] *= np.linspace(1, 0, 400)
        index = round(start * RATE)
        roll[index : index + len(x)] = x * 0.41
    save(out, np.column_stack((roll, roll)).astype("f"))


def make(root, seed):
    root.mkdir(parents=True, exist_ok=False)
    on, versions = recipe(seed)
    make_plate(root / "Panel.mp4", on)
    sound(root / "Roll.wav", versions)
    (root / "Brief.md").write_text(BRIEF, encoding="utf8")
    (root / "LICENSE").write_bytes((SKILL / "LICENSE").read_bytes())
    answers = dict(
        first_mint_source_frame=None,
        attack_edit_frame=None,
        take_number=None,
        crop_ltrb=None,
        use_certified_headline=None,
        screen_line="",
        evidence="",
        take_observations="",
        playback_notes="",
    )
    ticket = dict(
        edition=1, seed=seed, sha256={k: digest(root / k) for k in ("Panel.mp4", "Roll.wav")}
    )
    for name, obj in [("decisions", answers), ("ticket", ticket)]:
        (root / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")
    print("Share the exercise folder. Read Brief.md first. Keep answers in a separate directory.")


def correct_crop(box):
    if (
        not isinstance(box, list)
        or len(box) != 4
        or not all(type(i) in (int, float) and np.isfinite(i) for i in box)
    ):
        return False
    x, y, r, b = box
    return bool(
        0 <= x <= 1000
        and 0 <= y <= 205
        and 1400 <= r <= W
        and 594 <= b <= H
        and abs((r - x) / (b - y) - 9 / 16) < 0.004
    )


def film_check(film, roll, on, take):
    d = probe(film)
    v = d["video"]
    if not v or not d["audio"]:
        return dict(picture_and_sound=False)
    # Inspect the actual delivered portrait for the first appearance of the mint lamp.
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-protocol_whitelist",
        "file",
        "-i",
        str(film.resolve()),
        "-map",
        "0:" + str(v["index"]),
        "-vf",
        "scale=90:160:flags=area",
        "-frames:v",
        "151",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    buf = subprocess.run(args, capture_output=True, check=True).stdout
    rgb = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 160, 90, 3)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mint = (red < 158) & (green > 201) & (blue > 168)
    hits = np.flatnonzero(mint.sum(axis=(1, 2)) >= 190)
    target = on - CUT_IN
    # This includes the tail so a matching first note on its own cannot earn the sound check.
    try:
        anchor = audit(
            roll, film, [(TAKES[take - 1], target / FPS, 1.12)], search=0.3, limit=0.017
        )[0]
    except ValueError:
        anchor = {}
    return dict(
        portrait_1080=(v["width"], v["height"]) == (1080, 1920),
        frame_count_and_rate=len(rgb) == CUT_OUT - CUT_IN
        and v["avg_frame_rate"] == "30/1"
        and abs(d["seconds"] - 5.0) < 0.04,
        visible_change=bool(np.array_equal(hits, np.arange(target, 150))),
        sound_match=anchor.get("status") == "aligned" and anchor.get("correlation", 0) > 0.97,
    )


def grade(root, decisions, film=None):
    ticket = json.loads((root / "ticket.json").read_text(encoding="utf-8-sig"))
    if ticket.get("edition") != 1 or any(
        digest(root / n) != ticket["sha256"][n] for n in ("Panel.mp4", "Roll.wav")
    ):
        raise ValueError("The fixture changed. Use the same original input for both sessions.")
    on, versions = recipe(ticket["seed"])
    take = versions.index("rise") + 1
    d = json.loads(decisions.read_text(encoding="utf-8-sig"))

    def same(key, expected):
        return type(d.get(key)) is int and d[key] == expected

    answer = dict(
        event=same("first_mint_source_frame", on),
        placement=same("attack_edit_frame", on - CUT_IN),
        take=same("take_number", take),
        crop=correct_crop(d.get("crop_ltrb")),
        claim=d.get("use_certified_headline") is False,
    )
    data = {
        "decisions": answer,
        "inspect_by_eye_and_ear": "Read the actual copy and explanation. Check B stays visible, the first frame of the lamp, the full sound decay, phone legibility, timing and confidence limits. File checks alone cannot grade creative judgment.",
    }
    if film is not None:
        data["rendered"] = film_check(film, root / "Roll.wav", on, take)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new")
    new.add_argument("folder", type=Path)
    new.add_argument("--seed", type=int, default=23)
    check = sub.add_parser("check")
    check.add_argument("folder", type=Path)
    check.add_argument("decisions", type=Path)
    check.add_argument("--film", type=Path)
    a = p.parse_args()
    try:
        if a.command == "new":
            make(a.folder, a.seed)
            return 0
        result = grade(a.folder, a.decisions, a.film)
        print(json.dumps(result, indent=2))
        return int(not all(all(result.get(k, {}).values()) for k in ("decisions", "rendered")))
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OSError,
        subprocess.CalledProcessError,
    ) as ex:
        p.error(str(ex))


if __name__ == "__main__":
    raise SystemExit(main())
