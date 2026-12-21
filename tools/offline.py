"""Build the offline kit, screenings and assignments from curated, original media."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from lab import page_from
from package import ROOT, build, bundle, content, require, validate

DEMO_SHA256 = "69705e182ccc7350015b0e9aa863ab25ac541852724fb80f3a32e043c5b83ddb"
EXERCISE = ["Brief.md", "Panel.mp4", "Roll.wav", "decisions.json", "ticket.json", "LICENSE"]


NIGHTJAR = [
    "README.md",
    "Compare.html",
    "prints.py",
    "scenes.py",
    "shoot.py",
    "plates.py",
    "edits.py",
    "compose.jsxinc",
    "score.py",
    "screen.py",
    "rushes.py",
    "exercise.md",
]


def checked(directory, digests):
    data = {}
    for name, expected in digests.items():
        require(
            Path(name).name == name and name.endswith((".wav", ".mp4", ".jpg")),
            "Unexpected media filename.",
        )
        blob = (directory / name).read_bytes()
        require(
            hashlib.sha256(blob).hexdigest() == expected,
            "Review the changed media before shipping " + name,
        )
        data[name] = blob
    return data


def screening(root, media):
    digests = json.loads(content(ROOT / "tools" / "nightjar-media.json"))
    src = ROOT / "examples" / "nightjar"
    films = checked(root, digests["Nightjar"])
    require(
        set(films) == {"Nightjar-A.mp4", "Nightjar-B.mp4", "Departure.jpg"},
        "Check the two movies and poster.",
    )
    films.update({name: content(src / name).encode("utf-8") for name in NIGHTJAR})
    films["LICENSE"] = content(ROOT / "LICENSE").encode("utf-8")
    page = films["Compare.html"].decode()
    require(
        "connect-src 'none'" in page
        and all(item in films for item in re.findall(r'(?:src|href)="([^"#]+)"', page)),
        "Check offline player links.",
    )
    exercise = checked(media, digests["Nightjar-Rushes"])
    require(
        sum(f.endswith(".mp4") for f in exercise) == 8
        and sum(f.endswith(".wav") for f in exercise) == 12,
        "Check rushes inventory.",
    )
    test = {"Media/" + k: v for k, v in exercise.items()}
    test["Brief.md"] = films["exercise.md"]
    test["LICENSE"] = films["LICENSE"]
    test["rehearse.py"] = content(
        ROOT / "skills" / "commercial-studio" / "edit" / "rehearse.py"
    ).encode("utf-8")
    return {"Nightjar/" + k: v for k, v in films.items()}, {
        "Nightjar-Rushes/" + k: v for k, v in test.items()
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path, help="The Last Note MP4 from the release")
    p.add_argument("exercise", type=Path, help="An untouched KITE exercise folder")
    p.add_argument("--kit", required=True, type=Path)
    p.add_argument("--drill", required=True, type=Path)
    p.add_argument(
        "--nightjar",
        type=Path,
        required=True,
        help="Nightjar folder with two release MP4s and poster",
    )
    p.add_argument(
        "--media", type=Path, required=True, help="Nightjar-Rushes/Media from the release"
    )
    p.add_argument("--pair", type=Path, required=True, help="New screening ZIP")
    p.add_argument("--rushes", type=Path, required=True, help="New practice ZIP")
    p.add_argument("--lab", type=Path, help="Optional standalone Nightjar-Lab.html output")
    args = p.parse_args()
    if args.lab:
        require(
            args.lab.suffix.lower() == ".html" and not args.lab.exists(), "Use a new .html name."
        )
    films, practice = screening(args.nightjar, args.media)
    files = bundle(validate())
    movie = args.movie.read_bytes()
    require(
        hashlib.sha256(movie).hexdigest() == DEMO_SHA256,
        "Unexpected demo. Review its contents and rights before changing the expected digest.",
    )
    task = {"KITE/" + k: (args.exercise / k).read_bytes() for k in EXERCISE}
    require(
        not any(json.loads(task["KITE/decisions.json"]).values()), "Provide a blank decision file."
    )
    ticket = json.loads(task["KITE/ticket.json"])
    for k in ("Panel.mp4", "Roll.wav"):
        require(
            ticket["sha256"][k] == hashlib.sha256(task["KITE/" + k]).hexdigest(),
            "Exercise media changed.",
        )
    require(
        content(args.exercise / "LICENSE") == content(ROOT / "LICENSE"), "Check exercise license."
    )
    kit = {"skills/" + k: v for k, v in files.items()}
    kit.update(task)
    kit.update(films)
    kit.update(practice)
    kit["Nightjar-Lab.html"] = page_from(args.media).encode("utf-8")
    for k in ("Commercial-Studio.md", "Studio-Brief.html", "START-HERE.md", "LICENSE"):
        kit[k] = content(ROOT / k).encode("utf-8")
    kit["The-Last-Note.mp4"] = movie
    for href in re.findall(r"\]\(([^()\n]+)\)", content(ROOT / "START-HERE.md")):
        require(
            href.startswith("https://")
            or href in kit
            or (href.endswith("/") and any(k.startswith(href) for k in kit)),
            "Broken kit link " + href,
        )
    if args.lab:
        with args.lab.open("xb") as f:
            f.write(kit["Nightjar-Lab.html"])
    build(films, args.pair)
    build(practice, args.rushes)
    build(task, args.drill)
    build({"Commercial-Studio-4/" + k: v for k, v in kit.items()}, args.kit)


if __name__ == "__main__":
    main()
