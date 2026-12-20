"""Search reviewed techniques or index existing local sounds without copying media."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

BASE=Path(__file__).resolve().parents[1]/"assets"/"cases.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate(rows):
    require(isinstance(rows,list),"Library must be a JSON array.")
    seen=set()
    for row in rows:
        require(isinstance(row,dict) and row.get("kind") in ("lesson","sound"),"Choose lesson or sound.")
        need="key source moment use risk test"
        if row["kind"]=="lesson":
            require(row.get("stage") in ("observed","tested","kept","rejected"),"Choose a lesson stage.")
            need+=" observation"
            if row["stage"]!="observed":
                need+=" alternative result"
        else:
            need+=" file rights family"
            a,b=row.get("start"),row.get("end")
            require(type(a) in (int,float) and type(b) in (int,float)
                    and math.isfinite(a) and math.isfinite(b) and 0<=a<b,"Invalid excerpt times.")
        require(all(isinstance(row.get(k),str) and row[k].strip() for k in need.split()),
                "Each "+row["kind"]+" needs "+need+".")
        tags=row.get("tags")
        require(isinstance(tags,list) and tags and all(isinstance(x,str) and x.strip() for x in tags),
                "Give each entry at least one tag.")
        key=row["key"].strip().casefold()
        require(key not in seen,"Duplicate case key "+key)
        seen.add(key)
    return rows


def audio_check(row, root, cache):
    if row["kind"]!="sound":
        return
    file=Path(row["file"])
    require(not file.anchor and not set(":#?%\x00")&set(row["file"]) and ".." not in file.parts
            and not str(file).startswith(("\\","/")),"Use a plain filename below the media root.")
    root=root.resolve()
    f=(root/file).resolve()
    require(root in f.parents and f.is_file(),"Missing or external asset "+row["key"])
    if f not in cache:
        raw=subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0",
                                     "-show_entries","stream=duration,channels","-of","json",str(f)])
        streams=json.loads(raw).get("streams")
        require(streams and "duration" in streams[0],"Expected a file with timed audio.")
        h=hashlib.sha256()
        with f.open("rb") as source:
            for data in iter(lambda: source.read(1024*1024),b""):
                h.update(data)
        cache[f]=float(streams[0]["duration"]),h.hexdigest(),streams[0]["channels"]
    limit,digest,channels=cache[f]
    require(row["end"]<=limit+.001,"Excerpt exceeds source duration for "+row["key"])
    require("digest" not in row or row["digest"]==digest,"Source has changed for "+row["key"])
    row.update(digest=digest,channels=channels)


def search(rows,query,kind):
    return [r for r in rows if (not kind or r["kind"]==kind) and
            all(term.casefold() in json.dumps(r,ensure_ascii=False).casefold() for term in query)]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("terms",nargs="*")
    ap.add_argument("--book",type=Path,help="Optional local JSON array alongside the bundled examples")
    ap.add_argument("--kind",choices=("lesson","sound"))
    ap.add_argument("--root",type=Path,help="Check each local sound beneath this explicit media folder")
    ap.add_argument("--add",type=Path,help="One entry or a list to append to the local book")
    ap.add_argument("--out",type=Path,help="Write a NEW local book without the bundled examples")
    args=ap.parse_args()
    private=validate(read(args.book)) if args.book else []
    if args.add:
        require(args.out,"--add requires --out.")
        values=read(args.add)
        private+=values if isinstance(values,list) else [values]
    rows=validate(read(BASE)+read(BASE.with_name("techniques.json"))+private)
    if args.root:
        cache={}
        for row in private:
            audio_check(row,args.root,cache)
    if args.out:
        require(args.out.suffix.lower()==".json" and private,"Give a new .json file and local entries.")
        with args.out.open("x",encoding="utf-8") as f:
            json.dump(private,f,indent=2,ensure_ascii=False)
            f.write("\n")
    print(json.dumps(search(rows,args.terms,args.kind),indent=2))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        sys.exit("Library error - "+str(exc))
