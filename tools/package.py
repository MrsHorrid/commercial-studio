"""Validate the release sources and, optionally, create a portable skill ZIP."""

from __future__ import annotations

import argparse
import ast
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
    "after-effects": {".jsx", ".jsxinc", ".md", ".cjs", ".py", ".json"},
    "sources": {".py", ".md", ".json"},
    "edit": {".md", ".json", ".py"},
    "direct": {".py", ".md", ".json"},
    "review": {".py", ".md"},
    "blender": {".py", ".md"},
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
            require(
                len(rel.parts) == 2
                and p.suffix in EXTENSIONS.get(rel.parts[0], ())
                and not p.name.startswith("."),
                f"Unexpected file {rel}",
            )
        require(p.is_file(), f"Expected a regular file {rel}")
        text = content(p)
        require(text.strip() and "\x00" not in text, f"Empty or binary file {rel}")
        if p.suffix == ".json":
            json.loads(text)
        if p.suffix in {".jsx", ".jsxinc"}:
            for name in re.findall(r'^\s*#include\s+"([^"]+)"', text, flags=re.M):
                require(
                    (p.parent / name).is_file() and Path(name).name == name,
                    f"Missing include {name}",
                )
        files[SKILL.name + "/" + rel.as_posix()] = text.encode("utf-8")
    return files


def links():
    checked = 0
    for md in [
        ROOT / "README.md",
        ROOT / "Commercial-Studio.md",
        ROOT / "tools" / "README.md",
        *sorted((ROOT / "examples").rglob("*.md")),
        *sorted(SKILL.rglob("*.md")),
    ]:
        for href in re.findall(r"\]\(([^()\n]+)\)", content(md)):
            if href.startswith(("https://", "http://")):
                continue
            name, _, part = unquote(href).partition("#")
            target = (md.parent / name).resolve() if name else md
            scope = SKILL if md.is_relative_to(SKILL) else ROOT
            require(
                target.is_relative_to(scope) and target.is_file(),
                f"{md.name} has a broken link to {href}",
            )
            if part:
                headers = re.findall(r"^#+ (.*)$", content(target), flags=re.M)
                anchors = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headers]
                require(part in anchors, f"Missing section {part} in {name}")
            checked += 1
    return checked


LESSONS = {
    "editing": ("Creative Editing", "edit"),
    "direction": ("Shot Direction", "direct"),
    "sourcing": ("Footage Research", "sources"),
    "blender": ("Blender Shot Workshop", "blender"),
    "audio": ("Dialogue and Sound", "audio"),
    "after-effects": ("After Effects Assembly", "after-effects"),
    "review": ("Cut Review and Delivery", "review"),
}


def prompt_blocks():
    guide = content(ROOT / "Commercial-Studio.md").strip()
    require("</script" not in guide.lower(), "Illegal script terminator in guide.")
    lessons = {}
    for key, (name, subdir) in LESSONS.items():
        lesson = content(SKILL / subdir / "lesson.md").strip()
        # Standalone chat prompts cannot open skill-relative Markdown links.
        lesson = re.sub(r"\[([^\]\n]+)\]\((?!https?://)[^()\n]+\)", r"\1", lesson)
        lessons[key] = {"name": name, "text": lesson}
    value = json.dumps(lessons, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return {
        '<script id="guide" type="text/plain">': guide,
        '<script id="lessons" type="application/json">': value,
    }


def brief(refresh=False):
    path = ROOT / "Studio-Brief.html"
    page = content(path)
    for tag, body in prompt_blocks().items():
        require(page.count(tag) == 1, "Check prompt block " + tag)
        start = page.index(tag) + len(tag)
        end = page.index("</script>", start)
        if refresh:
            page = page[:start] + body + page[end:]
        else:
            require(
                page[start:end] == body, "Run tools/package.py --refresh-brief to sync the prompts."
            )
    for key, (name, folder) in LESSONS.items():
        require(f'<option value="{key}">{name}</option>' in page, f"Check selector for {folder}")
    require(
        "connect-src 'none'" in page and not re.search(r"<(?:img|script)\s+[^>]*src=", page),
        "Check the standalone page for dependencies.",
    )
    if refresh:
        path.write_text(page, encoding="utf-8", newline="\n")


def validate():
    files = skill_files()
    front = content(SKILL / "SKILL.md").split("---\n", 2)
    require(
        len(front) == 3
        and not front[0]
        and f"name: {SKILL.name}\n" in front[1]
        and "license: MIT" in front[1]
        and "\ndescription: " in front[1],
        "Check SKILL.md metadata.",
    )
    require(content(SKILL / "LICENSE") == content(ROOT / "LICENSE"), "License copies disagree.")
    brief()
    print(f"Checked {len(files)} skill files and {links()} local links.")
    return files


def build(files, dest):
    require(
        dest.suffix.lower() == ".zip" and not dest.resolve().is_relative_to(SKILL),
        "Use a new .zip path outside the installed skill.",
    )
    with zipfile.ZipFile(dest, "x") as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as archive:
        require(archive.testzip() is None, "Invalid ZIP member.")
        require(
            archive.namelist() == sorted(files)
            and all(archive.read(k) == v for k, v in files.items()),
            "ZIP contents differ from the validated sources.",
        )
    print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest.name)


# Each edition gets the complete local dependency set for its own procedures.
# The canonical guides and scripts are maintained only once.
UNITS = {
    "studio-editing": ["edit/"],
    "studio-direction": ["direct/"],
    "studio-sourcing": ["sources/"],
    "studio-blender": ["blender/", "camera/"],
    "studio-audio": [
        "audio/",
        "after-effects/recipes.md",
        "after-effects/Sunfold.jsx",
        "after-effects/Studio.jsxinc",
        "after-effects/Exposure.jsxinc",
        "after-effects/Motion.jsxinc",
    ],
    "studio-after-effects": [
        "after-effects/",
        "camera/",
        "references/workflow.md",
        "scripts/",
        "assets/",
        "audio/sunfold.py",
        "audio/inspect_audio.py",
        "references/direction.md",
        "references/production.md",
    ],
    "studio-review": [
        "review/",
        "scripts/delivery.py",
        "scripts/timecheck.py",
        "scripts/study.py",
        "references/review.md",
        "references/delivery.md",
        "assets/player.html",
        "audio/",
        "after-effects/recipes.md",
        "after-effects/Sunfold.jsx",
        "after-effects/Studio.jsxinc",
        "after-effects/Exposure.jsxinc",
        "after-effects/Motion.jsxinc",
    ],
}


def references_in(text):
    return [
        unquote(s.split("#")[0])
        for s in re.findall(r"\]\(([^()\n]+)\)", text)
        if not s.startswith(("https://", "http://", "#"))
    ]


def python_dependencies(path, text, files):
    """Follow direct local imports, even when the import lives inside a helper."""
    modules = {}
    for key in files:
        if key.endswith(".py"):
            rel = key.split("/", 1)[1]
            modules.setdefault(Path(rel).stem, []).append(rel)
    deps = set()
    for node in ast.walk(ast.parse(text, filename=path)):
        if isinstance(node, ast.ImportFrom):
            names = [node.module]
        elif isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        else:
            continue
        for mod in names:
            if mod in modules:
                require(len(modules[mod]) == 1, "Ambiguous local import " + mod)
                deps.add(modules[mod][0])
    if path.endswith("/scripts/studio.py"):
        deps.update(["assets/desk.html", "assets/screen.html"])
    return sorted(deps)


def unit_files(files, name):
    import posixpath

    folder = ROOT / "tools" / "units" / name
    body = content(folder / "entry.md")
    interface = content(folder / "openai.yaml")
    require(
        body.startswith("---\nname: " + name + "\n") and "$" + name in interface,
        "Check unit " + name,
    )
    keep = {
        name + "/SKILL.md": body.encode(),
        name + "/agents/openai.yaml": interface.encode(),
        name + "/LICENSE": files[SKILL.name + "/LICENSE"],
    }

    def add(path):
        source = SKILL.name + "/" + path
        require(source in files, "Missing dependency " + path + " in " + name)
        keep[name + "/" + path] = files[source]

    for path in files:
        rel = path[len(SKILL.name) + 1 :]
        if any(rel.startswith(f) if f.endswith("/") else rel == f for f in UNITS[name]):
            if (
                rel.startswith("scripts/test_")
                or rel in ("scripts/coach.py", "scripts/drill.py")
                or rel == "audio/test_inspect_audio.py"
            ):
                continue
            add(rel)
    scanned = set()
    while set(keep) - scanned:
        k = sorted(set(keep) - scanned)[0]
        scanned.add(k)
        text = keep[k].decode("utf8")
        refs = references_in(text) if k.endswith(".md") else []
        if k.endswith(".py"):
            for rel in python_dependencies(k, text, files):
                add(rel)
        if k.endswith(".cjs"):
            refs += re.findall(r'\bread\("([^"]+)"\)', text)
        if k.endswith((".jsx", ".jsxinc")):
            refs += re.findall(r'^\s*#include\s+"([^"]+)"', text, re.M)
        for ref in refs:
            dep = posixpath.normpath(posixpath.join(posixpath.dirname(k), ref))
            require(dep.startswith(name + "/"), "Cross-package link in " + k)
            if dep not in keep:
                add(dep[len(name) + 1 :])
    return keep


def bundle(files):
    body = files.copy()
    for name in UNITS:
        body.update(unit_files(files, name))
    require(len([x for x in body if x.endswith("/SKILL.md")]) == 1 + len(UNITS), "Unexpected entry count")
    print("Verified seven independent editions plus the full skill.")
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New ZIP filename. Omit to check without writing.")
    parser.add_argument(
        "--bundle", type=Path, help="New ZIP with eight self-contained skill folders."
    )
    parser.add_argument("--individual", type=Path, help="New directory for one ZIP per specialist.")
    parser.add_argument(
        "--refresh-brief",
        action="store_true",
        help="Update the guide and seven lessons in the offline HTML from source.",
    )
    args = parser.parse_args()
    try:
        if args.refresh_brief:
            brief(refresh=True)
        files = validate()
        units = bundle(files)
        if args.out:
            build(files, args.out)
        if args.bundle:
            build(units, args.bundle)
        if args.individual:
            args.individual.mkdir(parents=True, exist_ok=False)
            for k in sorted(UNITS):
                build(unit_files(files, k), args.individual / (k + ".zip"))
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
