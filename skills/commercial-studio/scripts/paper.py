"""Make a text-only product removal test. Captions time words, not actual voice or silence."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import unicodedata

TIME=r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})"
RANGE=re.compile(TIME+r"\s+-->\s+"+TIME+r"(?:\s+.*)?$")


def ms(items):
    h,m,s,f=map(int,items)
    return ((h*60+m)*60+s)*1000+f


def captions(text):
    out=[]
    for block in re.split(r"\n\s*\n",text.replace("\r\n","\n").lstrip("\ufeff").strip()):
        lines=block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines=lines[1:]
        match=RANGE.fullmatch(lines[0].strip()) if lines else None
        if not match or len(lines)<2:
            raise ValueError("Expected numbered SRT cues with start, end and text.")
        start,end=ms(match.groups()[:4]),ms(match.groups()[4:])
        line=" ".join(" ".join(lines[1:]).split())
        if not line or start>=end or (out and start<out[-1][0]):
            raise ValueError("Empty or out-of-order subtitle.")
        out.append((start,end,line))
    return out


def normalize(s):
    return unicodedata.normalize("NFKC",s).casefold()


def trial(p, srt=None):
    fps=Fraction(str(p["fps"]))
    end_ms=round(1000*p["frames"]/fps)
    beats=p["beats"]
    if srt is None:
        cues=[(round(1000*b["start"]/fps),round(1000*b["end"]/fps),b["voice"])
              for b in beats if b.get("voice","").strip()]
    else:
        cues=captions(srt)
        if any(b > end_ms+1 for _,b,_ in cues):
            raise ValueError("Caption runs past the declared cut.")
    # A later recap must not move the discovery forward. The complete set of
    # observations becomes available when the last new fact first appears.
    required=p.get("direction",{}).get("evidence",[])
    first={}
    for x in beats:
        if x.get("basis")!="recorded" or "observed" not in x or not x.get("witness","").strip():
            continue
        for fact in x.get("shows",[]):
            if fact in required:
                first.setdefault(fact,x["observed"])
    missing=[fact for fact in required if fact not in first]
    proof=max(first.values()) if first and not missing else None
    terms=p.get("direction",{}).get("probe_terms",[])
    if not isinstance(terms,list) or any(not isinstance(t,str) or not t.strip() for t in terms):
        raise ValueError("probe_terms must be a list of words or phrases.")
    omitted=[]
    for i,b in enumerate(beats):
        omit=b.get("omit",b["role"] in ("demo","action"))
        if type(omit) is not bool:
            raise ValueError("Set omit to true or false per beat.")
        if omit:
            omitted.append(i)
    lines=[]
    crossings=[]
    matches=[]
    for a,b,text in cues:
        touched=[i for i,x in enumerate(beats) if a<round(1000*x["end"]/fps) and b>round(1000*x["start"]/fps)]
        skip=any(i in omitted for i in touched)
        if skip and any(i not in omitted for i in touched):
            crossings.append(text)
        words={t for t in terms if re.search(r"(?<!\w)"+re.escape(normalize(t))+r"(?!\w)",normalize(text))}
        if words and proof is not None and a*fps<proof*1000:
            matches.append(dict(start=a/1000,text=text,terms=sorted(words)))
        lines.append(dict(start=a/1000,end=b/1000,text=text,hide=skip))
    return dict(scope="SRT cue windows" if srt is not None else "Proposed beat ranges",
                cut=[beats[i]["name"] for i in omitted],missing_evidence=missing,
                before_evidence=matches,proof_at=round(float(proof/fps),3) if proof is not None else None,
                survives=[dict(start=round(float(b["start"]/fps),3),picture=b["picture"])
                          for i,b in enumerate(beats) if i not in omitted],
                lines=lines,remaining_copy=" ".join(l["text"] for l in lines if not l["hide"]),
                crossing_cues=crossings,
                task="Name the decision still possible after removing the marked sections. An early word may set up a question. Check its meaning against the picture before calling it a spoiler.")


def main():
    if __package__:
        from .studio import inspect, read
    else:
        from studio import inspect, read
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan",type=Path)
    ap.add_argument("--srt",type=Path,help="Optional timed English or localized copy")
    args=ap.parse_args()
    p=read(args.plan)
    inspect(p)
    print(json.dumps(trial(p,args.srt.read_text(encoding="utf-8-sig") if args.srt else None),indent=2))


if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,ZeroDivisionError,OSError,OverflowError) as exc:
        sys.exit("Paper review error - "+str(exc))
