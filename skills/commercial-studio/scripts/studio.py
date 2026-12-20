"""Local shot planning, evidence tracking and synchronized review. Python 3.10+."""
import argparse
import csv
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys

if __package__:
    from . import direction, paper
else:
    # Support runpy.run_path from an editor or notebook.
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import direction, paper

BASE = Path(__file__).resolve().parents[1]
ROLES = ("hook", "problem", "demo", "turn", "payoff", "action", "bridge", "hold")
DECISIONS = ("keep", "test", "revise", "open")
SOURCES = ("recorded", "illustration", "pending", "planned")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def label(x):
    return isinstance(x, str) and bool(x.strip())


def rate(x):
    f = Fraction(str(x))
    require(1 <= f <= 240, "Use a frame rate from 1 to 240, e.g. 30 or 30000/1001.")
    return f


def seconds(n, fps):
    return round(float(n / fps), 4)


def local(path):
    return (label(path) and not any(c in path for c in ":?#%") and
            not any(ord(c) < 32 for c in path) and
            not path.lstrip().startswith(("/", "\\")))


def inspect(plan, through=None):
    require(isinstance(plan, dict), "Expected a JSON object.")
    fps = rate(plan.get("fps", 0))
    n = plan.get("frames")
    require(type(n) is int and 0 < n <= fps*86400, "frames must be a positive integer up to 24h")
    for k in ("title", "viewer", "promise", "version"):
        require(label(plan.get(k)), f"Missing {k}")
    beats = plan.get("beats")
    require(isinstance(beats, list) and beats, "Add at least one beat")
    sources = plan.get("sources", {})
    require(isinstance(sources, dict), "sources must map names to descriptions")
    for k,v in sources.items():
        require(label(k) and label(v), "Each source needs a name and description")
    for key in ("a", "b"):
        asset = plan.get(key, {})
        require(isinstance(asset,dict) and label(asset.get("name")), f"Name angle {key}")
        path = asset.get("file", "")
        require(path=="" or local(path), "Use relative local paths, or omit file and choose media in the desk")
        require(asset.get("crop", "fit") in ("fit", "top"), "crop must be fit or top")
    stems = plan.get("stems",{})
    direction.check_pairs(plan)
    require(isinstance(stems,dict) and not (stems.keys()-{"score","fx","vo"}), "Invalid stems")
    for path in stems.values():
        require(local(path),"Use relative local stem paths")
    issues = []
    seen, proof = set(), {}
    end = 0
    for i, b in enumerate(beats):
        q = f"Beat {i+1}"
        require(isinstance(b, dict), q+" needs a JSON object")
        for k in ("name","role","picture","sound","decision","test","basis"):
            require(label(b.get(k)), q+" needs "+k)
        require(b["role"] in ROLES and b["decision"] in DECISIONS and b["basis"] in SOURCES, q+" has an unknown role, decision or basis")
        for k in ("note","ref","source","change","voice","join","owner","witness"):
            require(isinstance(b.get(k, ""),str), q+" needs text in "+k)
        lo, hi = b.get("start"), b.get("end")
        require(type(lo) is type(hi) is int and lo == end and lo < hi <= n, f"{q} must begin at frame {end} and finish later within {n} frames")
        end = hi
        for k in ("shows", "needs"):
            a = b.get(k, [])
            require(isinstance(a, list) and all(label(x) for x in a), q+" needs a list of labels in "+k)
        def flag(kind, text):
            issues.append(dict(kind=kind, frame=lo, name=b["name"], text=text))
        if "observed" in b:
            require(type(b["observed"]) is int and lo <= b["observed"] < hi and b["basis"] == "recorded",
                    q+" needs a recorded observation inside the beat.")
        if b["decision"] == "revise":
            flag("revision", "Revision still open. Compare the change in context before closing it.")
        if "direction" not in plan and through is None:
            if b["role"]=="payoff" and not (b.get("needs") or (b["basis"]=="recorded" and b.get("shows"))):
                flag("link", "No declared payoff evidence. Link the consequence or specify a brand association in direction.")
            if b["decision"] in ("open","test"):
                flag("decision", "This timing sheet still has an open decision.")
        if b["basis"]=="recorded":
            require(b.get("source") in sources, q+" names no known recording")
        if b["basis"]=="planned" and b.get("shows"):
            flag("source","This proof is still planned. Inspect the recorded action and its result before claiming it.")
        if b["basis"]=="pending":
            flag("source","Verify the source before presenting this claim.")
        for k in b.get("needs", []):
            if k not in proof:
                flag("gap", f"No earlier recorded evidence for “{k}”. Add a sourced result or narrow the promise.")
        if b["basis"]=="recorded":
            for k in b.get("shows", []):
                proof[k]=lo
        if "settled" in b or "read" in b:
            settled, read = b.get("settled"), b.get("read")
            require(type(settled) is int and lo<=settled<hi and type(read) is int and read>0, q+" needs an absolute settled frame and a positive read length in frames")
            if read > hi-settled:
                flag("hold", f"Reading trial needs {read} frames. Only {hi-settled} remain after settling.")
        if "landing" in b:
            m=b["landing"]
            require(type(m) is int and lo<=m<hi, q+" landing must be inside its interval")
            require(("attack" in b)==("sync" in b), q+" needs both attack and sync, or neither")
            if "attack" in b:
                f=b["attack"]
                require(type(f) is int and 0<=f<n and b.get("sync") in ("contact","lead","tail","free"), q+" needs an attack frame and sync intent")
                if (b["sync"]=="contact" and f!=m) or (b["sync"]=="lead" and f>=m) or (b["sync"]=="tail" and f<=m):
                    flag("sync",f"Sound minus picture is {f-m:+d} frames. Check {b['sync']} intent.")
        else:
            require("attack" not in b and "sync" not in b, q+" needs the picture landing")
        seen.add(b["role"])
    require(end == n, f"End frame {end} differs from declared {n}")
    if "payoff" not in seen:
        issues.append(dict(kind="question",frame=0,name="Promise",text="What change pays off the opening?"))
    if "direction" in plan or through:
        issues.extend(direction.creative(plan,through or plan.get("phase","finish")))
    return issues


def source_video(path, fps, frames):
    """Inspect decoded video timestamps without writing any images."""
    require(path.is_file(), f"No local video at {path}")
    meta=subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_streams","-show_frames",
        "-show_entries","stream=width,height,time_base,avg_frame_rate:frame=best_effort_timestamp",
        "-of","json",str(path.resolve())],capture_output=True,text=True,encoding="utf-8")
    require(meta.returncode==0 and not meta.stderr.strip(), "ffprobe could not decode cleanly. "+meta.stderr[:250])
    data=json.loads(meta.stdout)
    require(data.get("streams"),"Missing video stream")
    v=data["streams"][0]
    rows=data.get("frames",[])
    require(len(rows)==frames,f"{path.name} has {len(rows)} decoded frames, expected {frames}")
    unit=Fraction(v["time_base"])
    for i,r in enumerate(rows):
        require("best_effort_timestamp" in r, f"Missing timestamp at frame {i}")
        delta=abs(r["best_effort_timestamp"]*unit-i/fps)
        require(delta <= min(unit, Fraction(1,10)/fps), f"{path.name} timestamp mismatch at {i}, check offset or VFR")
    return dict(file=path.name,dimensions=[v["width"],v["height"]],frames=len(rows),fps=str(fps))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(out, content):
    with out.open("x", encoding="utf-8",newline="") as f:
        f.write(content)
    print(out)


def review_json(obj):
    return json.dumps(obj, ensure_ascii=False,indent=2).replace("<",r"\u003c").replace("\u2028",r"\u2028").replace("\u2029",r"\u2029")


def draft(args):
    n=round(rate(args.fps)*Fraction(args.seconds))
    require(0 < n <= rate(args.fps)*86400,"Choose a duration of one frame to 24 hours.")
    return dict(title=args.title,version="v01",fps=args.fps,frames=n,viewer="",promise="",
        phase="concept", direction=direction.template(args.goal), pairs=[],
        a=dict(name="Reference"),b=dict(name="Candidate"),sources={},
        beats=[dict(start=0,end=n,name="",role="hook",picture="",sound="",join="",basis="planned",
                    decision="open",note="",test="",needs=[],shows=[])])

def table(out, plan):
    def cell(x):
        return "'"+x if isinstance(x,str) and x.lstrip().startswith(("=", "+", "-", "@")) else x
    fps=rate(plan["fps"])
    fields="start end name role picture join sound voice owner basis source decision note change test".split()
    with out.open("x",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(fields+["seconds","needs","shows"])
        for b in plan["beats"]:
            w.writerow([cell(b.get(k,"")) for k in fields]+[seconds(b["end"]-b["start"],fps)]+[cell(" / ".join(b.get(k,[]))) for k in ("needs","shows")])
    print(out)


def build(plan, issues, output, parent, compare=False, paper_test=None):
    if compare:
        require(plan.get("pairs"), "Pair comparable excerpts before opening a purpose review.")
    else:
        require(direction.timing(plan,"a")==direction.timing(plan,"b"),
                "Different clocks. Use compare with pairs instead of a synchronized desk.")
    for k in ("a","b"):
        item=plan[k]
        if item.get("file"):
            path=(parent/item["file"]).resolve()
            item["file"]=Path(os.path.relpath(path, output.resolve().parent)).as_posix()
            if not path.is_file():
                print("Media unavailable, use the local file picker for "+item["name"], file=sys.stderr)
    for k,src in plan.get("stems",{}).items():
        plan["stems"][k]=Path(os.path.relpath((parent/src).resolve(),output.resolve().parent)).as_posix()
    data=dict(plan=plan,issues=issues,rate=float(rate(plan["fps"])))
    if compare:
        data["clocks"]={k:dict(frames=t[0],fps=float(t[1])) for k in ("a","b") for t in [direction.timing(plan,k)]}
        if paper_test:
            data["paper"]=paper_test
    template=(BASE/"assets"/("screen.html" if compare else "desk.html")).read_text(encoding="utf-8-sig")
    require(template.count("/*PROJECT*/null")==1, "Review template is missing")
    write(output,template.replace("/*PROJECT*/null",review_json(data)))


def cli():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    new=sub.add_parser("init",help="Start a new project brief")
    new.add_argument("output",type=Path)
    new.add_argument("--title",required=True)
    new.add_argument("--seconds",default="30")
    new.add_argument("--fps", default="30")
    new.add_argument("--goal", choices=("sales","brand"), default="sales")
    for action in ["check","desk","compare","csv"]:
        cmd=sub.add_parser(action)
        cmd.add_argument("plan",type=Path)
        if action=="check":
            cmd.add_argument("--strict",action="store_true",help="Return 2 on unresolved review questions")
            cmd.add_argument("--through",choices=direction.PHASES,help="Run creative checks through this phase, including on old sheets")
            cmd.add_argument("--media",action="store_true",help="Decode both local files and check timestamps with ffprobe")
            cmd.add_argument("--srt",type=Path,help="Include the text-only removal test using candidate subtitles")
        else:
            cmd.add_argument("output",type=Path)
            if action=="compare":
                cmd.add_argument("--srt",type=Path,help="Attach a text-only product removal test from B captions")
    args=ap.parse_args()
    if args.action=="init":
        write(args.output,review_json(draft(args)))
        return 0
    p=read(args.plan)
    through=getattr(args,"through",None)
    flags=inspect(p,through)
    test=None
    if getattr(args,"srt",None):
        test=paper.trial(p,args.srt.read_text(encoding="utf-8-sig"))
    elif args.action in ("compare","check") and any(b.get("voice","").strip() for b in p["beats"]):
        test=paper.trial(p)
    if args.action=="check":
        phase=through or (p.get("phase","finish") if "direction" in p else "timing only")
        info=dict(title=p["title"],frames=p["frames"],beats=len(p["beats"]),phase=phase,
                  result="open" if flags else "no recorded issues in this scope",
                  scope="Declared observations only. A clear report cannot judge effectiveness.",questions=flags)
        if p.get("exercise"):
            info["scope"]="Fictional exercise. No real product or audience result is verified."
        if test:
            info["paper"]={key:test[key] for key in ("scope","cut","remaining_copy","proof_at",
                          "missing_evidence","before_evidence","crossing_cues","task")}
        if args.media:
            sides=[k for k in ("a","b") if p[k].get("file")]
            require("b" in sides and ("a" in sides or not p.get("pairs")), "Give B and each paired A a local file.")
            info["media"]=[source_video(args.plan.parent/p[k]["file"],t[1],t[0]) for k in sides for t in [direction.timing(p,k)]]
        print(json.dumps(info, ensure_ascii=True,indent=2))
        return 2 if args.strict and flags else 0
    if args.action in ("desk","compare"):
        build(p,flags,args.output,args.plan.parent,args.action=="compare",test)
    else:
        table(args.output,p)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except (ValueError, OSError, KeyError, ZeroDivisionError, OverflowError) as exc:
        sys.exit("Studio input error - "+str(exc))
