"""Level-match two existing performances or score excerpts in a local blind listening page."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from urllib.parse import quote


def excerpt(path, window, folder):
    path=Path(path).resolve()
    if not path.is_file():
        raise ValueError("Select an existing local audio file.")
    meta=subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries",
                                  "stream=channels,duration","-of","json",str(path)])
    streams=json.loads(meta).get("streams",[])
    if not streams or streams[0].get("channels") not in (1,2) or "duration" not in streams[0]:
        raise ValueError("Choose a mono or stereo file with a known duration.")
    length=float(streams[0]["duration"])
    a,b=window or (0.,length)
    if not (0<=a<b<=length+.001 and .4<=b-a<=300):
        raise ValueError("Use a 0.4–300 second range inside the recording.")
    # Match what the listener hears with a two-speaker layout, including mono dialogue.
    fx="ebur128=dualmono=true:peak=true:framelog=verbose"
    proc=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-nostats","-ss",str(a),
                         "-i",str(path),"-t",str(b-a),"-map","0:a:0",
                         "-af",f"atrim=duration={b-a:.9f},"+fx,"-f","null","-"],
                        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    summary=proc.stderr.decode(errors="replace").rsplit("Summary:",1)[-1]
    match=re.search(r"\bI:\s+(-?[0-9.]+)\s+LUFS",summary)
    if proc.returncode or not match or float(match[1])<=-69.99:
        raise ValueError("The excerpt is silent, too short or failed measurement.")
    return dict(name=path.name,src=quote(Path(os.path.relpath(path,folder)).as_posix(),safe="/"),
                start=a,end=b,lufs=float(match[1]))


def match(pair):
    target=min(-16.,*(x["lufs"] for x in pair))
    for x in pair:
        x["gain"]=10**((target-x["lufs"])/20)
        if not 0<x["gain"]<=1 or not math.isfinite(x["gain"]):
            raise ValueError("Invalid level match.")
    return target


def build(paths, windows, out, question):
    if out.suffix.lower()!=".html" or out.exists() or not question.strip():
        raise ValueError("Give a listening question and a new .html output.")
    pair=[excerpt(src,window,out.resolve().parent) for src,window in zip(paths,windows)]
    if len(pair)!=2 or pair[0]==pair[1]:
        raise ValueError("Choose two distinct takes or windows.")
    target=match(pair)
    secrets.SystemRandom().shuffle(pair)
    src=Path(__file__).resolve().with_name("audition.html").read_text(encoding="utf-8")
    data=json.dumps(dict(clips=pair,target=target,question=question),ensure_ascii=True).replace("<",r"\u003c")
    with out.open("x",encoding="utf-8") as f:
        f.write(src.replace("/*AUDITION*/null",data))
    print(f"Blind order saved. Estimated playback target {target:.1f} LUFS. Original files unchanged.")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("first",type=Path)
    ap.add_argument("second",type=Path)
    ap.add_argument("output",type=Path)
    for name in ("a","b"):
        ap.add_argument("--"+name,type=float,nargs=2,metavar=("IN","OUT"),help="Source range in seconds")
    ap.add_argument("--question",required=True)
    args=ap.parse_args()
    build([args.first,args.second],[args.a,args.b],args.output,args.question)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        sys.exit("Listening error - "+str(exc))
