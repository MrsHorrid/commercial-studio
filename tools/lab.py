"""Build the self-contained Nightjar edit lab from the published practice media."""

import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tempfile
import wave

from package import ROOT, content, require


def sheets(path):
    n = int(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(path),
            ]
        )
    )
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-n",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(path),
                "-vf",
                "scale=270:480:flags=lanczos,tile=4x4",
                "-an",
                "-fps_mode",
                "passthrough",
                "-quality",
                "86",
                "-compression_level",
                "3",
                "-c:v",
                "libwebp",
                str(Path(tmp) / "sheet%03d.webp"),
            ],
            check=True,
        )
        data = [
            base64.b64encode(file.read_bytes()).decode()
            for file in sorted(Path(tmp).glob("*.webp"))
        ]
    require(len(data) == (n + 15) // 16, "Check frame tiling " + path.name)
    return {"length": n, "sheets": data}


def sound(path):
    with wave.open(str(path), "rb") as f:
        n = f.getnframes() // 1920
        require(f.getparams()[:4] == (2, 3, 48000, n * 1920), "Check practice audio " + path.name)
        # Keep the upper 16 bits of each signed little-endian 24-bit sample for browser listening.
        pcm = f.readframes(n * 1920)
        words = bytearray(n * 1920 * 4)
        words[::2], words[1::2] = pcm[1::3], pcm[2::3]
    out = BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((2, 2, 48000, n * 1920, "NONE", "not compressed"))
        w.writeframes(words)
    return {"length": n, "wav": base64.b64encode(out.getvalue()).decode()}


def page_from(media):
    files = json.loads(content(ROOT / "tools" / "nightjar-media.json"))["Nightjar-Rushes"]
    page = content(ROOT / "tools" / "lab.html")
    data = {}
    for name, wanted in files.items():
        path = media / name
        require(
            path.parent.resolve() == media.resolve()
            and not path.is_symlink()
            and hashlib.sha256(path.read_bytes()).hexdigest() == wanted,
            "Use the original rushes for " + name,
        )
        data[name] = sheets(path) if name.endswith(".mp4") else sound(path)
    require(
        len(data) == 20 and sum(s["length"] for s in data.values() if "sheets" in s) == 668,
        "Incomplete media bank",
    )
    require(page.count("NIGHTJAR_DATA") == 1 and "connect-src 'none'" in page, "Check template")
    bank = json.dumps(data, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")
    result = page.replace("NIGHTJAR_DATA", bank).replace(
        "LICENSE_TEXT", content(ROOT / "LICENSE").strip()
    )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path, help="Nightjar-Rushes/Media from the release")
    p.add_argument("--out", required=True, type=Path, help="New standalone .html file")
    a = p.parse_args()
    require(a.out.suffix == ".html" and not a.out.exists(), "Use a new .html path.")
    result = page_from(a.media)
    with a.out.open("x", encoding="utf-8", newline="\n") as f:
        f.write(result)
    print(f"Packed 668 picture frames and 12 sound sources in {a.out.name}.")


if __name__ == "__main__":
    main()
