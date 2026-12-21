"""Create a self-contained, inspectable JSX build next to an edit plan. Does not launch Adobe."""

from __future__ import annotations
import argparse, json, math, re, subprocess
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def num(v):
    return type(v) in (float, int) and math.isfinite(v)


def pair(v):
    return isinstance(v, list) and len(v) == 2 and all(num(n) for n in v)


def color(x):
    return isinstance(x, str) and re.fullmatch("[a-fA-F0-9]{6}", x)


def local(path, folder):
    require(
        isinstance(path, str)
        and path
        and not set(path) & set('\\:?%"*<>|\n\r')
        and not Path(path).is_absolute()
        and ".." not in Path(path).parts,
        "Use forward slashes and a relative file name in the job.",
    )
    f = (folder / path).resolve(strict=True)
    require(f.is_file() and f.is_relative_to(folder.resolve()), "Missing local job file.")
    return f


def validate(d, folder):
    for k in ["width", "height"]:
        require(type(d[k]) == int and 64 <= d[k] <= 16384, "Check frame dimensions.")
    rate = Fraction(str(d["fps"]))
    require(1 <= rate <= 99, "Use a rate the host can represent.")
    require(
        type(d["frames"]) == int and 1 <= d["frames"] <= rate * 1800,
        "Choose an edit under 30 minutes.",
    )
    d["fps"] = float(rate)
    require(
        isinstance(d["title"], str) and re.fullmatch(r"[\w\- ]{1,60}", d["title"]),
        "Use a simple comp title.",
    )
    fonts = {}
    previous = 0
    for shot in d["shots"]:
        require(isinstance(shot["name"], str) and shot["name"].strip(), "Name each shot.")
        require(
            type(shot["start"]) == type(shot["end"]) == int
            and shot["start"] == previous
            and previous < shot["end"] <= d["frames"],
            "A shot has a gap, overlap or invalid frame.",
        )
        duration = shot["end"] - previous
        previous = shot["end"]
        require(color(shot.get("color", "11141C")), "Check background color.")
        if "media" in shot:
            f = local(shot["media"], folder)
            require(
                f.suffix.lower()
                in (
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".webp",
                    ".mov",
                    ".mp4",
                    ".tif",
                    ".tiff",
                    ".exr",
                    ".mxf",
                    ".avi",
                    ".psd",
                ),
                "Unsupported plate type.",
            )
            require(
                type(shot.get("first", 0)) == int and shot.get("first", 0) >= 0,
                "Invalid first frame.",
            )
            for k in ("position", "anchor", "to", "burn"):
                if k in shot:
                    require(pair(shot[k]), "Expected " + k + " pair.")
            for k in ("scale", "to_scale"):
                if k in shot:
                    require(num(shot[k]) and shot[k] > 0, "Expected positive percent scale.")
            require(num(shot.get("rotation", 0)), "Check rotation.")
        if "wave" in shot:
            w = shot["wave"]
            require(
                isinstance(w, list)
                and 2 <= len(w) <= 700
                and all(num(v) and 0 <= v <= 1 for v in w),
                "Use 2..700 positive waveform samples in [0,1].",
            )
            require(
                color(shot["accent"]) and 0 <= shot["attack"] < shot["release"] <= duration,
                "Wave needs accent, attack and release.",
            )
        for element in ["titles", "bars"]:
            for q in shot.get(element, []):
                require(
                    type(q["in"]) == type(q["out"]) == int and 0 <= q["in"] < q["out"] <= duration,
                    "Set relative in and out frames inside " + shot["name"],
                )
                require(
                    pair(q["at"]) and color(q["color"]), "Check placement or six digit hex color."
                )
                if element == "bars":
                    require(
                        pair(q["size"]) and min(q["size"]) > 0 and num(q.get("angle", 0)),
                        "Use positive width and height in size.",
                    )
                    continue
                require(
                    num(q["size"])
                    and q["size"] > 0
                    and q["size"] <= 1200
                    and num(q["max"])
                    and q["max"] > 0,
                    "Check type size or maximum width.",
                )
                require(
                    isinstance(q["text"], str)
                    and q["text"].strip()
                    and not re.search(r"[\r\n]", q["text"]),
                    "Use one line per title.",
                )
                require(
                    num(q.get("rise", 48))
                    and type(q.get("settle", 6)) == int
                    and q.get("settle", 6) >= 0,
                    "Invalid title animation.",
                )
                require("paths" not in q, "Use outline_font to supply type.")
                if q.get("outline_font"):
                    from contours import font, draw

                    path = local(q["outline_font"], folder)
                    weight = q.get("weight", None)
                    key = (path, weight)
                    if key not in fonts:
                        fonts[key] = font(path, weight)
                    shape = draw(q["text"], *fonts[key])
                    q["paths"] = shape
        for m in shot.get("marks", []):
            require(
                isinstance(m, list)
                and len(m) == 2
                and type(m[0]) == int
                and 0 <= m[0] < duration
                and isinstance(m[1], str),
                "Cue marker outside shot.",
            )
    require(previous == d["frames"], "Expected contiguous shots to the last frame.")
    for stem in d.get("audio", []):
        require(
            local(stem, folder).suffix.lower() in (".wav", ".aiff", ".aif"),
            "Use time-aligned uncompressed audio.",
        )
    return d


def compile_plan(path, name, headless=False):
    require(
        re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", name),
        "Choose a safe version name, e.g. Edit03.",
    )
    for suffix in (".jsx", ".aep", ".log"):
        require(
            not (path.parent / (name + suffix)).exists(),
            "Use a fresh version. Existing " + suffix + " preserved.",
        )
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    d = validate(raw, path.parent)
    d["name"] = name
    d["headless"] = bool(headless)

    # Only embed whitelisted data structures, never live JavaScript from a plan.
    def safe(v):
        if isinstance(v, dict):
            for field, a in v.items():
                require(field not in ("__proto__", "prototype", "constructor"), "Unsupported key.")
                safe(a)
        elif isinstance(v, list):
            for a in v:
                safe(a)
        elif isinstance(v, str):
            require(not any(ord(a) < 32 for a in v), "Remove control characters from text.")

    safe(d)
    value = json.dumps(d, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    text = (
        "(function(){\nvar plan="
        + value
        + ";\n"
        + (HERE / "Studio.jsxinc").read_text(encoding="utf8")
        + "\n"
        + (HERE / "Native.jsxinc").read_text(encoding="utf8")
        + "\n}());\n"
    )
    dest = path.parent / (name + ".jsx")
    with dest.open("x", encoding="utf8") as stream:
        stream.write(text)
    print("Prepared", dest, "Read it before running it in a fresh After Effects session.")
    return dest


def plate(root, sub, name, length):
    folder = root / sub / "frames"
    all_files = sorted(folder.glob(name + "_*.png"))
    require(
        [p.name for p in all_files] == [f"{name}_{i:04d}.png" for i in range(1, length + 1)],
        "Missing numbered frames in " + sub,
    )
    out = root / (name + ".mov")
    require(
        not out.exists(),
        "Preserve existing " + name + ".mov. Use a new directory or compile an existing plan.",
    )
    sizes = set()
    for f in all_files:
        with f.open("rb") as fd:
            signature = fd.read(24)
        require(
            signature[:8] == b"\x89PNG\r\n\x1a\n" and len(signature) == 24, "Bad frame " + f.name
        )
        sizes.add(
            (int.from_bytes(signature[16:20], "big"), int.from_bytes(signature[20:24], "big"))
        )
    require(
        len(sizes) == 1 and list(sizes)[0] == (1080, 1920),
        "Lab needs the 100 percent portrait PNGs.",
    )
    subprocess.run(
        [
            "ffmpeg",
            "-n",
            "-v",
            "error",
            "-xerror",
            "-framerate",
            "25",
            "-start_number",
            "1",
            "-i",
            str(folder / (name + "_%04d.png")),
            "-frames:v",
            str(length),
            "-an",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le",
            "-c:v",
            "prores_ks",
            "-profile:v",
            "2",
            "-threads",
            "6",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            str(out),
        ],
        check=True,
    )


def lab(root):
    file = root / "cut.json"
    require(
        not file.exists() and not any((root / (s + ".mov")).exists() for s in ["Reel", "Paper"]),
        "Existing plates or plan. Use compile on cut.json or choose a fresh exercise folder.",
    )
    waves = json.loads((root / "lab/waves.json").read_text())
    plate(root, "transport", "Reel", 136)
    plate(root, "tear", "Paper", 96)
    ivory = "FFF6E6"
    orange = "FF8044"
    mint = "5FE6D6"
    ink = "0B1116"

    def title(
        text, a, b, y, size, color=ivory, cap=830, font="Arial-BoldMT", x=508, settle=6, rise=58
    ):
        return dict(
            text=text,
            **{"in": a},
            out=b,
            at=[x, y],
            color=color,
            size=size,
            max=cap,
            font=font,
            settle=settle,
            rise=rise,
        )

    def bar(a, b, y, col, x=508, w=814, h=9):
        return {"in": a, "out": b, "at": [x, y], "size": [w, h], "color": col}

    shots = []

    def shot(a, b, name, plate=None, offset=0, burn=None, **kw):
        obj = dict(start=a, end=b, name=name, color=ink, **kw)
        if plate:
            obj.update(media=plate + ".mov", first=offset)
        if burn:
            obj.update(burn=burn)
        shots.append(obj)

    serif = "TimesNewRomanPS-BoldMT"

    def meta(a, b, tag, accent, position):
        return [
            title(tag, a, b, 242, 42, ivory, 445, "Arial-BoldMT", 238, 0, 0),
            title(position, a, b, 242, 42, accent, 195, "Arial-BoldMT", 802, 0, 0),
        ]

    shot(
        0,
        42,
        "01 / Reel",
        "Reel",
        0,
        [720, 1460],
        titles=[
            title("Two", 0, 42, 1105, 184),
            title("takes.", 6, 42, 1319, 257, orange, 825, serif),
        ],
        bars=[bar(11, 42, 1490, orange)],
        marks=[[1, "motor catches"]],
    )
    for i, a in enumerate([42, 138]):
        ac = [orange, mint][i]
        shot(
            a,
            a + 43,
            ["02 / First", "05 / Second"][i],
            wave=waves[i],
            accent=ac,
            attack=2,
            release=42,
            titles=meta(0, 43, "SOURCE IN", ac, ["00:00.20", "00:02.20"][i])
            + [
                title("0" + str(i + 1), 0, 43, 687, 575, ivory, 790, "Arial-BoldMT", 502, 5, 33),
                title(["Cut short.", "Rings out."][i], 21, 43, 1365, 125, ac, 807, serif),
            ],
            bars=[bar(0, 43, 299, ac)],
            marks=[[2, "take starts"], [20, "same moment"]],
        )
        if not i:
            shot(85, 107, "03 / Key", "Reel", 42, [1050, 1490], marks=[[5, "rewind contact"]])
            shot(
                107,
                138,
                "04 / Return",
                "Reel",
                64,
                [837, 1416],
                titles=[
                    title("Hear the", 0, 31, 1168, 119),
                    title("end.", 4, 31, 1347, 228, orange, 727, serif),
                ],
            )
    shot(
        181,
        271,
        "06 / Decision",
        "Paper",
        0,
        titles=[
            title("Keep the", 60, 90, 1115, 131),
            title("last note.", 65, 90, 1300, 186, mint, 808, serif),
        ],
        bars=[bar(72, 90, 1454, mint)],
        marks=[[34, "first fibre"], [51, "tear reaches far end"]],
    )
    shot(271, 288, "07 / Play", "Reel", 95, marks=[[7, "play contact"]])
    shot(288, 312, "08 / Level", "Reel", 112, [1063, 1514], marks=[[4, "unbroken replay starts"]])
    shot(
        312,
        357,
        "09 / Resolve",
        titles=[
            title("TAKE", 0, 45, 586, 205),
            title("02", 3, 45, 959, 573, mint),
            title("Let it ring.", 8, 45, 1359, 150, ivory, 814, serif),
        ],
        bars=[bar(8, 45, 1240, mint)],
    )
    ed = dict(
        title="The Last Note",
        width=1080,
        height=1920,
        fps=25,
        frames=357,
        shots=shots,
        audio=["lab/mix/" + k + ".wav" for k in ["Music", "Effects", "Archive"]],
    )
    with file.open("x", encoding="utf8") as fp:
        json.dump(ed, fp, indent=2)
    return file


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("lab", "compile"))
    p.add_argument("input", type=Path)
    p.add_argument("--name", default="LastNote")
    p.add_argument(
        "--headless",
        action="store_true",
        help="Only for a new, isolated session. Quit after saving.",
    )
    args = p.parse_args()
    try:
        path = lab(args.input) if args.mode == "lab" else args.input
        compile_plan(path, args.name, args.headless)
    except (
        ValueError,
        KeyError,
        TypeError,
        ZeroDivisionError,
        OSError,
        ImportError,
        subprocess.CalledProcessError,
    ) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
