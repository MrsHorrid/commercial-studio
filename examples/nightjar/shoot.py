"""Build the Nightjar sets in fresh Blender sessions. Default to one small proof per set."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from edits import MEDIA

BASE = Path(__file__).resolve().parent
# One decisive pose, then the final adaptive sample cap for each plate.
POSE = {
    "clock": (29, 20),
    "ticket": (27, 25),
    "approach": (24, 24),
    "berth": (32, 32),
    "night": (37, 26),
    "alarm": (39, 21),
    "morning": (53, 28),
    "summit": (61, 30),
}


def run(args):
    subprocess.run([str(x) for x in args], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path, help="A new output directory")
    p.add_argument(
        "--fonts",
        required=True,
        type=Path,
        help="Directory containing the four local typefaces in README.md",
    )
    p.add_argument("--blender", default="blender", help="Path to Blender 5.2 or its name on PATH")
    p.add_argument("--only", nargs="+", choices=list(MEDIA), help="Make just these sets")
    p.add_argument(
        "--full",
        action="store_true",
        help="Render the complete selected plates at 1080 × 1920. This can take a long time.",
    )
    p.add_argument("--cpu", action="store_true", help="Turn off GPU rendering")
    a = p.parse_args()
    exe = shutil.which(a.blender)
    if not exe:
        p.error("Cannot find Blender. Supply --blender with the path to your executable.")
    root = a.job.resolve()
    if root.exists():
        p.error("Choose a fresh job folder. Existing work is preserved.")
    fonts = a.fonts.resolve()
    for name in ("arialbd", "georgiab", "impact", "consolab"):
        if not (fonts / (name + ".ttf")).is_file():
            p.error("Missing local font " + name + ".ttf")
    run([sys.executable, "-B", BASE / "prints.py", fonts, root / "Print"])
    for shot in dict.fromkeys(a.only or MEDIA):
        pose, cap = POSE[shot]
        key, count = MEDIA[shot]
        out = root / "renders" / key
        print("Rendering", shot, count if a.full else 1, "frames", flush=True)
        cmd = [
            exe,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "8",
            "-P",
            BASE / "scenes.py",
            "--",
            shot,
            out,
            "--fonts",
            fonts,
            "--prints",
            root / "Print",
            "--save",
            "--frames",
            f"1-{count}" if a.full else pose,
            "--percent",
            100 if a.full else 30,
            "--samples",
            cap if a.full else 4,
        ]
        if a.cpu:
            cmd.append("--cpu")
        run(cmd)
        if not (out / (shot + ".blend")).is_file():
            raise ValueError("Missing Blender file for " + shot)
        for i in range(1, count + 1) if a.full else [pose]:
            if not (out / (shot + "_%04d.png" % i)).is_file():
                raise ValueError(f"Missing {shot} frame {i}")
    print("Review the", "sequences" if a.full else "proofs", "in", root / "renders")


if __name__ == "__main__":
    main()
