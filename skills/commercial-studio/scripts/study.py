"""Measure existing short films and inspect a crop at selected frames. No video or audio export."""
import argparse
import base64
from fractions import Fraction
from html import escape
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def get(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise ValueError(r.stderr.decode(errors="replace")[-750:] or "Decode failed.")
    return r.stdout


def probe(path):
    if not path.is_file():
        raise ValueError("Choose a local movie.")
    raw = get(["ffprobe","-v","error","-show_entries",
               "stream=width,height,codec_type,duration,avg_frame_rate,start_time,nb_frames:format=duration",
               "-of","json",str(path.resolve())])
    meta = json.loads(raw)
    videos = [s for s in meta["streams"] if s["codec_type"]=="video"]
    if not videos:
        raise ValueError("Missing picture.")
    v=videos[0]
    fps=Fraction(v["avg_frame_rate"])
    dur=float(v.get("duration",meta.get("format",{}).get("duration",0)))
    if not (0<dur<=300 and 1<=fps<=120):
        raise ValueError("Use a short 1–120 fps clip up to 300 seconds.")
    return v, fps, dur, next((s for s in meta["streams"] if s["codec_type"]=="audio"),None)


def command(path):
    return ["ffmpeg","-v","error","-nostdin","-xerror","-noautorotate","-i",str(path.resolve())]


def changes(path, crop):
    # Do not infer a narrative cut from a peak. Motion, flashes and occlusion also score.
    args=command(path)+["-map","0:v:0","-vf",crop+"scale=64:36:flags=area,format=gray",
                        "-fps_mode","passthrough","-t","301","-f","rawvideo","pipe:1"]
    frames=np.frombuffer(get(args),np.uint8).reshape(-1,64*36)
    if len(frames)<2:
        raise ValueError("Need at least two decoded pictures.")
    delta=np.zeros(len(frames))
    # Separate chunks to keep memory use small on long high-rate recordings.
    for i in range(1,len(frames),512):
        part=frames[i-1:i+512].astype(np.int16)
        delta[i:i+512]=np.abs(np.diff(part,axis=0)).mean(axis=1)
    return delta


def energy(path):
    args=command(path)+["-map","0:a:0","-vn","-t","301","-ac","1","-ar","16000","-f","f32le","pipe:1"]
    x=np.frombuffer(get(args),"<f4")
    blocks=x[:(len(x)//160)*160].reshape(-1,160)
    if not len(blocks) or not np.isfinite(blocks).all():
        raise ValueError("Empty or nonfinite audio.")
    return 10*np.log10(np.maximum(1e-12,np.mean(blocks**2,axis=1)))


def ranges(values, minimum):
    boundary = np.flatnonzero(np.diff(np.r_[0,np.asarray(values,dtype=int),0]))
    return [(int(a),int(b)) for a,b in boundary.reshape(-1,2) if b-a>=minimum]


def peaks(series, distance, count):
    keep=[]
    for i in np.argsort(-series,kind="stable"):
        if series[i]<=0:
            break
        if all(abs(i-j)>=distance for j in keep):
            keep.append(int(i))
            if len(keep)>=count:
                break
    return sorted(keep)


def report(path, top=False, count=16):
    v,fps,dur,a=probe(path)
    if top and int(v["height"]) < int(v["width"])*9/16:
        raise ValueError("The upper 16:9 crop does not fit.")
    crop="crop=iw:iw*9/16:0:0," if top else ""
    delta=changes(path,crop)
    r=float(fps)
    result={"source":path.name,"width":v["width"],"height":v["height"],"crop":"top" if top else "fit",
            "decoded_frames":len(delta),"fps":str(fps),"duration_s":round(dur,4),
            "clock":"Frame numbers start at 0. Seconds use average fps. Verify VFR and final timing in the editor.",
            "limits":"Picture change can be a cut, move or flash. Low change does not guarantee legibility. Audio cues use a mono fold-down. Listen to confirm.",
            "picture_peaks":[],"low_change_frames":ranges(delta[0:]<=1.25,max(2,round(.28*r)))}
    levels=None
    if a:
        offset=float(a.get("start_time",0))-float(v.get("start_time",0))
        levels=energy(path)
        result["audio_offset_s"]=round(offset,5)
        result["quiet_s"]=[[round(x*.01+offset,3),round(y*.01+offset,3)] for x,y in ranges(levels<-48,20)]
        # Compare 30 ms windows to the preceding 100 ms and reject near-silence.
        if len(levels)>13:
            power=10**(levels/10)
            past=np.convolve(power,np.ones(10)/10,"valid")[:-3]
            future=np.convolve(power,np.ones(3)/3,"valid")[10:]
            rise=10*np.log10(future/past)
            rise[(future<1e-5)|(rise<5)]=0
            result["audio_rises_s"]=[round((i+10)*.01+offset,3) for i in peaks(rise,28,count)]
    for i in peaks(delta,max(1,round(.25*r)),count):
        row=dict(frame=i,seconds=round(i/r,4),change=round(float(delta[i]),2))
        if levels is not None:
            near=round((i/r-offset)*100)
            lo,hi=max(0,near-25),min(len(levels),near+26)
            if lo<hi and levels[lo:hi].max()>-48:
                t=(lo+int(levels[lo:hi].argmax()))*.01+offset
                row["nearby_loudest_ms"]=round((t-i/r)*1000)
        result["picture_peaks"].append(row)
    return result

def sheet(path, frames, top=False):
    _,fps,_,_=probe(path)
    if not (1<=len(frames)<=48 and list(frames)==sorted(set(frames)) and frames[0]>=0):
        raise ValueError("Choose 1–48 distinct frame numbers in ascending order.")
    choose="+".join("eq(n\\,"+str(i)+")" for i in frames)
    crop="crop=iw:iw*9/16:0:0," if top else ""
    # A consecutive image pipe avoids approximate time seeks.
    raw=get(command(path)+["-map","0:v:0","-vf","select="+choose+","+crop+"scale=640:-2",
                          "-fps_mode","passthrough","-frames:v",str(len(frames)),
                          "-vcodec","mjpeg","-q:v","3","-f","image2pipe","pipe:1"])
    shots=raw.split(b"\xff\xd9")
    if len(shots)!=len(frames)+1 or shots[-1]:
        raise ValueError("Missing frame. Check the zero-based decoded frame numbers.")
    blocks=[]
    for n,content in zip(frames,shots):
        url=base64.b64encode(content+b"\xff\xd9").decode("ascii")
        blocks.append(f'<figure><img alt="Frame {n}" src="data:image/jpeg;base64,{url}">'
                      f'<figcaption>F {n:04d} &nbsp; / &nbsp; {float(n/fps):.3f}s</figcaption></figure>')
    return """<!doctype html><html lang="en"><meta charset="utf-8"><title>Frame review</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{margin:3vw;background:#121315;color:#f5f2eb;font:16px/1.5 system-ui}
h1{font:normal 30px Georgia}label{margin-right:24px}input{accent-color:#ffaf73}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:18px;margin-top:22px}
figure{margin:0;min-width:0}figcaption{font:13px Consolas,monospace;color:#bbb;padding-top:8px}
img{display:block;width:100%}
#mono:checked~main img{filter:grayscale(1)}
#small:checked~main{grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),200px))}
</style><h1>"""+escape(path.name)+"""</h1>
<input type="checkbox" id="mono"><label for="mono">Grayscale</label>
<input type="checkbox" id="small"><label for="small">200 px test</label>
<main>"""+"".join(blocks)+"</main></html>"


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("--top",action="store_true",help="Inspect a 16:9 film at the top of a tall recording")
    ap.add_argument("--peaks",type=int,default=16)
    ap.add_argument("--sheet",type=Path,help="Optional new local HTML contact sheet of existing frames")
    ap.add_argument("--frames",nargs="+",type=int)
    ap.add_argument("--out",type=Path,help="New JSON report instead of stdout")
    args=ap.parse_args()
    if bool(args.frames)!=bool(args.sheet) or not 1<=args.peaks<=100:
        raise ValueError("Use --sheet and --frames together, with 1–100 peaks.")
    if (args.sheet and args.sheet.suffix.lower()!=".html") or (args.out and args.out.suffix.lower()!=".json"):
        raise ValueError("Use .html for the sheet and .json for the report.")
    if any(p and p.exists() for p in (args.out,args.sheet)):
        raise ValueError("Choose new output filenames.")
    data=report(args.source,args.top,args.peaks)
    if args.sheet:
        page=sheet(args.source,args.frames,args.top)
        with args.sheet.open("x",encoding="utf-8") as f:
            f.write(page)
    if args.out:
        with args.out.open("x",encoding="utf-8") as f:
            json.dump(data,f,indent=2)
    else:
        print(json.dumps(data,indent=2))


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,ZeroDivisionError,OverflowError) as exc:
        sys.exit("Study error - "+str(exc))
