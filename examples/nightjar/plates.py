"""Encode intact Cycles image sequences as silent ProRes plates for the native project."""

from pathlib import Path
import argparse
import subprocess
from edits import MEDIA, FPS


def conform(root, job, name):
    directory, n = MEDIA[name]
    src = root / directory
    tested = [src / (name + "_%04d.png" % i) for i in range(1, n + 1)]
    if not all(p.is_file() for p in tested):
        raise ValueError("Missing frames in " + str(src))
    dest = job / "Plates"
    dest.mkdir(exist_ok=True, parents=True)
    movie = dest / (name + ".mov")
    args = [
        "ffmpeg",
        "-n",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-framerate",
        str(FPS),
        "-start_number",
        "1",
        "-i",
        str(src / (name + "_%04d.png")),
        "-frames:v",
        str(n),
        "-an",
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv422p10le",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "prores_ks",
        "-profile:v",
        "3",
        "-threads",
        "6",
        str(movie),
    ]
    subprocess.run(args, check=True)
    number = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=nb_frames",
            "-of",
            "default=nw=1:nk=1",
            str(movie),
        ]
    )
    if int(number) != n:
        raise ValueError("Check frame count for " + name)
    print(name, n, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("renders", type=Path)
    p.add_argument("job", type=Path)
    p.add_argument("--only", nargs="+", choices=list(MEDIA))
    a = p.parse_args()
    for name in a.only or MEDIA:
        conform(a.renders, a.job, name)
