"""Exercise the local source in isolated skill folders. Never runs a downloaded archive."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from package import bundle, validate, require


def run(cmd, work):
    proc = subprocess.run(cmd, cwd=work, capture_output=True, timeout=80)
    require(
        proc.returncode == 0,
        f"{work.name} / {cmd[-2:]} failed. " + proc.stderr.decode(errors="replace")[-450:],
    )
    return proc.stdout


def main():
    table = bundle(validate())
    for key in sorted(x for x in table if x.endswith("/SKILL.md")):
        name = key.split("/", 1)[0]
        with TemporaryDirectory(prefix="solo-skill-") as tmp:
            folder = Path(tmp) / name
            for k, src in table.items():
                if k.startswith(name + "/"):
                    out = Path(tmp) / k
                    out.parent.mkdir(exist_ok=True, parents=True)
                    out.write_bytes(src)
            count = 0
            for p in sorted(folder.rglob("*.py")):
                txt = p.read_text(encoding="utf8")
                if (
                    "ArgumentParser" in txt
                    and p.name != "stage.py"
                    and not p.name.startswith("test_")
                ):
                    help_text = run(
                        [sys.executable, "-B", "-E", "-X", "utf8", str(p), "--help"], folder
                    )
                    require(b"--help" in help_text, "Empty CLI help for " + str(p))
                    count += 1
            jsx = folder / "after-effects/check_motion.cjs"
            if jsx.is_file():
                run(["node", str(jsx)], folder)
                count += 1
            print(f"{name}  {count} isolated command checks", flush=True)
    print("Blender and After Effects need separate native checks. See tools/README.md.")


if __name__ == "__main__":
    main()
