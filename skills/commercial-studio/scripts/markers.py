"""Turn beat starts or pinned review notes into a non-executable sheet for AE."""
import argparse
import sys
from collections import defaultdict
from pathlib import Path
if __package__:
    from .studio import inspect, rate, read, require, write, label
    from .direction import timing
else:
    from studio import inspect, rate, read, require, write, label
    from direction import timing


def screening(p, export, side):
    """Map only notes actually pinned to this film. Never stretch A notes onto B."""
    inspect(p)
    require(isinstance(export,dict) and export.get("format")=="screen-2"
            and export.get("revision")==p["title"]+" · "+p["version"]
            and isinstance(export.get("media"),dict)
            and all(export["media"].get(k)==p[k]["name"] for k in ("a","b")),
            "Choose the original films and matching revision.")
    import json
    clocks={k:{"frames":timing(p,k)[0],"fps":float(timing(p,k)[1])} for k in ("a","b")}
    ranges=[[[0,clocks[k]["frames"]] for k in ("a","b")]]+[[r["a"],r["b"]] for r in p["pairs"]]
    signature=export.get("signature")
    require(isinstance(signature,str) and json.loads(signature)==[export["revision"],clocks,ranges],
            "Screening notes refer to a different set of excerpts.")
    require(isinstance(export.get("notes"),list),"Expected screening notes.")
    out=[]
    for n in export["notes"]:
        require(isinstance(n,dict) and n.get("view") in ("a","b","ab")
                and type(n.get("part")) is int and 0<=n["part"]<len(ranges)
                and n.get("mix") in ("a","b","mute") and (n["mix"]=="mute" or n["mix"] in n["view"])
                and label(n.get("text")) and type(n.get("time")) in (int,float) and n["time"]>=0,
                "Malformed screening note.")
        spans=ranges[n["part"]]
        limit=0
        for i,k in enumerate(("a","b")):
            if k in n["view"]:
                lo,hi=spans[i]
                r=clocks[k]["fps"]
                limit=max(limit,(hi-lo)/r)
                require(type(n.get(k)) is int and n["time"]<=86400 and
                        n[k]==min(hi-1,lo+int(n["time"]*r+.0001)), "Incorrect note frame.")
            else:
                require(k not in n, "Note is pinned to a hidden side.")
        require(n["time"]<=limit,"Note beyond excerpt.")
        if side in n["view"]:
            out.append(dict(frame=n[side],mix=n["mix"],text=n["text"]))
    require(out, "No notes for this side.")
    n,r=timing(p,side)
    label_text=p["title"]+" · "+p["version"]+" · "+side.upper()
    require(all(len(t["text"].encode("utf-16-le"))<=4000 for t in out), "Use shorter notes.")
    groups=defaultdict(list)
    for item in out:
        groups[item["frame"]].append("["+item["mix"]+"] "+item["text"])
    return format_sheet(n,r,label_text,export["media"],groups)


def sheet(p, notes=None):
    flags = inspect(p)
    groups=defaultdict(list)
    if notes is None:
        for b in p["beats"]:
            groups[b["start"]].append(b["decision"].upper()+" | "+b["name"]+" | "+b["test"])
        for q in flags:
            groups[q["frame"]].append(q["text"])
    else:
        require(isinstance(notes,dict) and notes.get("revision")==p["title"]+" · "+p["version"]
                and notes.get("frames")==p["frames"] and rate(notes["fps"])==rate(p["fps"]),
                "Notes refer to a different revision or timing.")
        require(isinstance(notes.get("notes"),list),"Expected an exported list of notes.")
        require(isinstance(notes.get("media"),dict)
                and all(label(notes["media"].get(k)) for k in ("a", "b")),
                "Missing media labels. Export the notes again from the desk.")
        for note in notes["notes"]:
            require(isinstance(note,dict) and type(note.get("frame")) is int
                    and 0<=note["frame"]<p["frames"] and label(note.get("text"))
                    and note.get("mix") in ["a","b","bed","solo","mute"],"Invalid review note.")
            groups[note["frame"]].append("["+note["mix"]+"] "+note["text"])
    return format_sheet(p["frames"],rate(p["fps"]),p["title"]+" · "+p["version"],
                        notes["media"] if notes is not None else None,groups)


def format_sheet(n, fps, revision, media, groups):
    require(groups and len(groups)<=5000,"Use 1 to 5000 distinct marker frames.")
    def clean(s):
        return " ".join(s.replace("\x00","").split())
    title=clean(revision)
    if media is not None:
        title += " | A = " + clean(media["a"]) + " | B = " + clean(media["b"])
    out=[f"STUDIO1\t{n}\t{float(fps):.10f}\t{title}"]
    for frame in sorted(groups):
        s=clean("  //  ".join(groups[frame]))
        require(0<len(s.encode('utf-16-le'))<=4000, f"Use shorter, nonempty notes at frame {frame}.")
        out.append(f"{frame}\t{s}")
    return "\n".join(out)+"\n"


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--notes",type=Path)
    cli.add_argument("--side",choices=("a","b"),default="b",help="Choose the native timeline for a screening export")
    args=cli.parse_args()
    try:
        p=read(args.plan)
        data=read(args.notes) if args.notes else None
        if isinstance(data,dict) and data.get("format")=="screen-2":
            result=screening(p,data,args.side)
        else:
            require(args.side=="b","--side a requires an export from compare.")
            result=sheet(p,data)
        write(args.output,result)
    except (ValueError, OSError, KeyError, OverflowError, ZeroDivisionError) as exc:
        sys.exit("Studio marker error - "+str(exc))
