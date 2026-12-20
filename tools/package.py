"""Validate the release sources and, optionally, create a portable skill ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "commercial-studio"
EXTENSIONS = {
    "agents": {".yaml"},
    "assets": {".html", ".json"},
    "audio": {".html", ".md", ".py"},
    "camera": {".md", ".py"},
    "after-effects": {".jsx", ".jsxinc", ".md", ".cjs"},
    "references": {".md"},
    "scripts": {".py"},
}


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def content(file):
    return file.read_text(encoding="utf-8").replace("\r\n", "\n")


def skill_files():
    require(SKILL.resolve() == SKILL, "Expected a local skill folder.")
    files = {}
    for p in sorted(SKILL.rglob("*")):
        rel = p.relative_to(SKILL)
        if "__pycache__" in rel.parts:
            continue
        require(p.resolve() == p and not p.is_symlink(), f"Unexpected link {rel}")
        if p.is_dir():
            require(str(rel) in EXTENSIONS, f"Unexpected directory {rel}")
            continue
        if str(rel) not in {"LICENSE", "SKILL.md"}:
            require(len(rel.parts) == 2 and p.suffix in EXTENSIONS.get(rel.parts[0], ())
                    and not p.name.startswith("."), f"Unexpected file {rel}")
        require(p.is_file(), f"Expected a regular file {rel}")
        text = content(p)
        require(text.strip() and "\x00" not in text, f"Empty or binary file {rel}")
        if p.suffix == ".json":
            json.loads(text)
        if p.suffix in {".jsx", ".jsxinc"}:
            for name in re.findall(r'^\s*#include\s+"([^"]+)"', text, flags=re.M):
                require((p.parent/name).is_file() and Path(name).name == name, f"Missing include {name}")
        files[SKILL.name + "/" + rel.as_posix()] = text.encode("utf-8")
    return files


def links():
    checked = 0
    for md in [ROOT/"README.md", ROOT/"Commercial-Studio.md", ROOT/"tools"/"README.md",
               *sorted(SKILL.rglob("*.md"))]:
        for href in re.findall(r"\]\(([^()\n]+)\)", content(md)):
            if href.startswith(("https://","http://")):
                continue
            name, _, part = unquote(href).partition("#")
            target = (md.parent/name).resolve() if name else md
            scope = SKILL if md.is_relative_to(SKILL) else ROOT
            require(target.is_relative_to(scope) and target.is_file(), f"{md.name} has a broken link to {href}")
            if part:
                headers = re.findall(r"^#+ (.*)$", content(target), flags=re.M)
                anchors = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headers]
                require(part in anchors, f"Missing section {part} in {name}")
            checked += 1
    return checked


def validate():
    files = skill_files()
    front = content(SKILL/"SKILL.md").split("---\n", 2)
    require(len(front)==3 and not front[0] and f"name: {SKILL.name}\n" in front[1]
            and "license: MIT" in front[1] and "\ndescription: " in front[1], "Check SKILL.md metadata.")
    require(content(SKILL/"LICENSE")==content(ROOT/"LICENSE"), "License copies disagree.")
    guide = content(ROOT/"Commercial-Studio.md").strip()
    page = content(ROOT/"Studio-Brief.html")
    require('<script id="guide" type="text/plain">'+guide+'</script>' in page, "Sync the brief builder guide.")
    require("</script" not in guide.lower(), "The standalone guide cannot contain a script terminator.")
    require('connect-src \'none\'' in page and not re.search(r"<(?:img|script)\s+[^>]*src=", page),
            "Check the standalone page for dependencies.")
    print(f"Checked {len(files)} skill files and {links()} local links.")
    return files


def build(files, dest):
    require(dest.suffix.lower()==".zip" and not dest.resolve().is_relative_to(SKILL),
            "Use a new .zip path outside the installed skill.")
    with zipfile.ZipFile(dest, "x") as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, (2026,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as archive:
        require(archive.testzip() is None, "Invalid ZIP member.")
        require(archive.namelist()==sorted(files) and all(archive.read(k)==v for k,v in files.items()),
                "ZIP contents differ from the validated sources.")
    print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New ZIP filename. Omit to check without writing.")
    args = parser.parse_args()
    try:
        files = validate()
        if args.out:
            build(files, args.out)
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
