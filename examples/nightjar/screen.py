"""Encode the two Nightjar picture masters and the original aligned mixes in a new folder."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import wave


def picture(path):
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "fatal",
            "-select_streams",
            "v:0",
            "-count_frames",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(result)["streams"][0]
    if (
        info["width"],
        info["height"],
        Fraction(info["avg_frame_rate"]),
        int(info["nb_read_frames"]),
    ) != (1080, 1920, 25, 450):
        raise ValueError(f"Expected 450 portrait frames at 25 fps in {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path, help="Folder containing Sound/A/Mix.wav and Sound/B/Mix.wav")
    p.add_argument("a", type=Path, help="Picture master for A in Rec.709 video range")
    p.add_argument("b", type=Path, help="Picture master for B in Rec.709 video range")
    p.add_argument("screening", type=Path, help="New folder for both cuts")
    p.add_argument(
        "--player",
        action="store_true",
        help="Include Compare.html for the original edits. Update the notes if you recut them.",
    )
    args = p.parse_args()
    player = Path(__file__).with_name("Compare.html")
    if args.player and not player.is_file():
        p.error("Place Compare.html alongside screen.py")
    if args.a.resolve() == args.b.resolve():
        p.error("Choose a different master for each cut")
    work = []
    for key, shot in [("A", args.a), ("B", args.b)]:
        picture(shot)
        mix = args.job / "Sound" / key / "Mix.wav"
        with wave.open(str(mix), "rb") as w:
            if (w.getnframes(), w.getframerate(), w.getnchannels()) != (864000, 48000, 2):
                p.error("Expected 18 seconds of stereo audio")
        work.append((key, shot, mix, args.screening / ("Nightjar-" + key + ".mp4")))
    args.screening.mkdir(exist_ok=False, parents=True)
    for key, shot, mix, dest in work:
        print("Encoding", key, flush=True)
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-n",
                "-v",
                "fatal",
                "-xerror",
                "-i",
                str(shot),
                "-i",
                str(mix),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-vf",
                "scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p,setsar=1",
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "slow",
                "-maxrate",
                "24M",
                "-bufsize",
                "40M",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ar",
                "48000",
                "-metadata",
                "title=Nightjar " + key,
                str(dest),
            ],
            check=True,
        )
        picture(dest)
    if args.player:
        shutil.copyfile(player, args.screening / player.name)
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-n",
                "-v",
                "error",
                "-i",
                str(work[1][-1]),
                "-vf",
                r"select=eq(n\,90),scale=720:1280:flags=lanczos",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(args.screening / "Departure.jpg"),
            ],
            check=True,
        )
    print("Check sound, picture and handoffs in", args.screening)


if __name__ == "__main__":
    main()
