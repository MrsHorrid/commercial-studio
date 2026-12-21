"""Make the 12-second editing exercise from the full Nightjar plates and stems."""

import argparse
from pathlib import Path
import subprocess
import wave
from edits import FPS, MEDIA

# Each select keeps the space before and after its action. Units are 25 fps frames.
SOUNDS = {
    "platform": ("A", "World", 91, 149),
    "wheels": ("B", "World", 211, 253),
    "air": ("B", "World", 300, 398),
    "room": ("B", "World", 144, 182),
    "stamp": ("A", "Close", 0, 49),
    "flip": ("A", "Close", 50, 91),
    "chatter": ("B", "Close", 257, 291),
    "door": ("B", "Close", 110, 145),
    "switch": ("B", "Close", 165, 212),
    "rings": ("B", "Close", 293, 334),
    "pulse": ("A", "Music", 0, 450),
    "rest": ("B", "Music", 0, 450),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path, help="Project with Plates and Sound")
    p.add_argument("out", type=Path, help="New directory for media only")
    a = p.parse_args()
    a.out.mkdir(exist_ok=False, parents=True)
    for key, (_, n) in sorted(MEDIA.items()):
        dest = a.out / (key + ".mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-n",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(a.job / "Plates" / (key + ".mov")),
                "-map",
                "0:v:0",
                "-an",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-vf",
                "scale=450:800:flags=lanczos,setsar=1,format=yuv420p",
                "-color_primaries",
                "bt709",
                "-colorspace",
                "bt709",
                "-color_trc",
                "bt709",
                "-c:v",
                "libx264",
                "-crf",
                "16",
                "-preset",
                "slow",
                "-movflags",
                "+faststart",
                "-g",
                "25",
                str(dest),
            ],
            check=True,
        )
        count = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_read_frames",
                "-of",
                "csv=p=0",
                str(dest),
            ]
        )
        if int(count) != n:
            raise ValueError("Unexpected duration in " + key)
        print(key, n, flush=True)
    for key, (v, stem, start, end) in sorted(SOUNDS.items()):
        src = a.job / "Sound" / v / (stem + ".wav")
        with wave.open(str(src), "rb") as w:
            if w.getparams()[:4] != (2, 3, 48000, 864000):
                raise ValueError("Unexpected stem format")
            w.setpos(start * (48000 // FPS))
            samples = w.readframes((end - start) * (48000 // FPS))
        with (a.out / (key + ".wav")).open("xb") as fd, wave.open(fd, "wb") as target:
            target.setnchannels(2)
            target.setsampwidth(3)
            target.setframerate(48000)
            target.writeframes(samples)
        print(key, end - start)


if __name__ == "__main__":
    main()
