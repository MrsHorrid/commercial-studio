"""Two independent 18-second cuts. Labels in Blender are 1-based. Timeline ranges are half open."""

from pathlib import Path
import argparse
import json

FPS = 25
MEDIA = {
    "clock": ("before", 60),
    "ticket": ("pass", 58),
    "approach": ("rush", 80),
    "berth": ("sleeper", 110),
    "night": ("cross", 68),
    "alarm": ("after", 62),
    "morning": ("dawn", 84),
    "summit": ("alps", 146),
}
CUTS = {
    "A": [
        (0, 50, "ticket", 1),
        (50, 100, "clock", 5),
        (100, 150, "approach", 24),
        (150, 200, "berth", 22),
        (200, 250, "night", 13),
        (250, 300, "alarm", 9),
        (300, 350, "morning", 12),
        (350, 400, "summit", 30),
        (400, 450, "brand", 1),
    ],
    "B": [
        (0, 31, "clock", 8),
        (31, 69, "ticket", 15),
        (69, 119, "approach", 11),
        (119, 213, "berth", 7),
        (213, 258, "night", 11),
        (258, 295, "alarm", 12),
        (295, 352, "morning", 10),
        (352, 450, "summit", 3),
    ],
}
WORDS = {
    "A": [[150, 200, 1368], [300, 350, 1368], [400, 450, 942]],
    "B": [[127, 179, 1388], [303, 352, 1388], [377, 450, 1371]],
}
NAMES = {
    "clock": "Last minute",
    "ticket": "A berth for one",
    "approach": "The departure",
    "berth": "Window seat",
    "night": "Overnight",
    "alarm": "The other clock",
    "morning": "Open",
    "summit": "Above the valley",
    "brand": "Nightjar",
}


def events(which):
    out = {}
    cursor = 0
    for start, end, name, label in CUTS[which]:
        if start != cursor or end <= start:
            raise ValueError("Check cut at " + str(start))
        cursor = end
        if name in MEDIA and label + end - start - 1 > MEDIA[name][1]:
            raise ValueError("Insufficient frames for " + name)
        out[name] = start - label
    if cursor != 450:
        raise ValueError("Expected 450 frames")
    return out


def make(root, out, auto=False):
    code = Path(__file__).with_name("compose.jsxinc").read_text(encoding="utf8")
    if not out or not out.isascii() or not out.isalnum() or len(out) > 27:
        raise ValueError("Simple version name required")
    for ext in (".aep", ".log", ".jsx"):
        if (root / (out + ext)).exists():
            raise ValueError("Please use a new build name")
    for variant in CUTS:
        events(variant)
        for stem in ("Music", "World", "Close"):
            if not (root / "Sound" / variant / (stem + ".wav")).is_file():
                raise ValueError("Missing sound stem")
    for name in MEDIA:
        if not (root / "Plates" / (name + ".mov")).is_file():
            raise ValueError("Missing " + name + ".mov")
    info = {"edits": CUTS, "names": NAMES, "words": WORDS, "out": out, "isolated": auto}
    script = (
        "(function(){\nvar plan=" + json.dumps(info, ensure_ascii=True) + ";\n" + code + "\n})();\n"
    )
    with (root / (out + ".jsx")).open("x", encoding="utf-8") as f:
        f.write(script)
    print("Read", out + ".jsx", "then run in a fresh empty After Effects session.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path)
    p.add_argument("name")
    p.add_argument(
        "--isolated", action="store_true", help="Close only in a separate empty batch instance"
    )
    a = p.parse_args()
    make(a.job, a.name, a.isolated)
