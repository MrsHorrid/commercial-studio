"""Keep a small production moving across context changes. The coach reads local files and never orders media."""

from __future__ import annotations
import argparse, hashlib, json, os, re, tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RUN = (BASE / "references/run.md").read_text(encoding="utf-8")
LESSONS = {
    k.lower(): v.strip() for k, v in re.findall(r"^## (\w+)\n(.*?)(?=^## |\Z)", RUN, re.S | re.M)
}
PROOFS = {
    "scope": "A one-line brief plus available inputs, timebase and permissions.",
    "premise": "The before, observable proof, decision and one reason to reject the idea.",
    "sequence": "How the feeling turns, the missing material to seek, what carries attention and what to save for later.",
    "rough": "The watched rough sequence, an alternate passage and the reason the chosen arrangement flows better.",
    "sources": "The verified source log, exact selects and any limitations.",
    "voice": "The listened dialogue edit or selected takes and a timing map.",
    "board": "A timed shot list and test of the hardest join.",
    "build": "Inspected plates or a rendered motion test with its source.",
    "assembly": "The editable timeline and a real rough cut.",
    "mix": "The time-aligned master and named stems, with a listening note.",
    "review": "The important defect and its revised result at specific timestamps.",
    "delivery": "The actual film, playback observations, project and credits as requested.",
}
READ = {
    "scope": "references/run.md",
    "sequence": "edit/lesson.md",
    "rough": "edit/lesson.md",
    "premise": "edit/lesson.md",
    "sources": "sources/lesson.md",
    "voice": "audio/lesson.md",
    "board": "direct/lesson.md",
    "build": "references/shoot.md",
    "assembly": "after-effects/lesson.md",
    "mix": "audio/lesson.md",
    "review": "review/lesson.md",
    "delivery": "references/delivery.md",
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def flow(mode, features):
    if mode == "review":
        return ["scope", "review"]
    seq = ["scope", "premise", "sequence"]
    if "sources" in features:
        seq += ["sources"]
    if "voice" in features and mode == "produce":
        seq += ["voice"]
    seq += ["board"]
    if mode == "pitch":
        return seq
    seq += ["build", "assembly", "rough"]
    if "silent" not in features:
        seq += ["mix"]
    return seq + ["review", "delivery"]


def initialize(brief, mode, use):
    features = list(dict.fromkeys(t.strip() for t in use.split(",") if t.strip()))
    need(
        set(features) <= {"voice", "sources", "blender", "ae", "silent", "generated"},
        "Use a comma list of sources,voice,blender,generated,ae,silent.",
    )
    need(not ("voice" in features and "silent" in features), "Choose voice or silent.")
    need(brief.strip(), "Supply a one-line brief.")
    return dict(
        version=1,
        brief=brief.strip(),
        mode=mode,
        use=features,
        sequence=flow(mode, features),
        notes={},
        history=[],
    )


def snapshot(path, root):
    p = path if path.is_absolute() else root / path
    p = p.resolve(strict=True)
    need(
        p.is_relative_to(root) and p.is_file() and p.stat().st_size > 0 and p.name != "run.json",
        "Provide a nonempty, job-relative artifact other than run.json.",
    )
    h = hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return dict(path=p.relative_to(root).as_posix(), bytes=p.stat().st_size, sha256=h.hexdigest())


def stale(d, root):
    bad = []
    for k, n in d["notes"].items():
        for f in n["files"]:
            try:
                if snapshot(Path(f["path"]), root) == f:
                    continue
            except (ValueError, OSError):
                pass
            bad.append((k, f["path"]))
    return bad


def guide(d, stage):
    page = READ[stage]
    if stage == "build":
        if "blender" in d["use"]:
            page = "blender/lesson.md"
        elif "generated" not in d["use"]:
            page = "sources/lesson.md"
    if stage == "assembly" and "ae" not in d["use"]:
        page = "references/workflow.md"
    return page


def info(d, stage):
    page = guide(d, stage)
    s = LESSONS[stage]
    proof = PROOFS[stage]
    if d["mode"] == "review" and stage == "review":
        s = "View the supplied cut at its own speed. Note the first failure, strongest success and their times. Distinguish what you watched from what you inferred. If access is missing, report the gap. Leave the project and source media alone."
        proof = "A verdict, evidence and highest-value edit to test. No new edit."
    if d["mode"] == "pitch" and stage == "board":
        s = "Specify each beat, time, image, gesture, line, sound, visual proof and one decisive test to run if production is authorized."
        proof = "A timed treatment. Stop before production."
    if d["mode"] == "pitch":
        s += " Stop at a pitch. List the materials to find later. Do not order or render."
    if d["mode"] == "review":
        s += " End with findings only. Do not change the edit."
    return "\n".join([stage.upper() + "   Read " + page, s, "Return " + proof])


def next_task(d):
    return next((k for k in d["sequence"] if k not in d["notes"]), None)


def report(d, root, full=False):
    lines = [
        "BRIEF   " + d["brief"],
        "Mode " + d["mode"] + "     Routes " + (", ".join(d["use"]) or "local"),
    ]
    for k in d["sequence"]:
        if k not in d["notes"]:
            continue
        n = d["notes"][k]
        lines.append(k + " [" + n["status"] + "] " + n["observed"] + "  ->  " + n["decision"])
        if n["files"]:
            lines.append("  " + ", ".join(f["path"] for f in n["files"]))
    if full and d["history"]:
        lines.append(str(len(d["history"])) + " earlier decisions in run.json.")
    old = stale(d, root)
    if old:
        lines += [
            "Changed or missing artifact. Reinspect before relying on it. " + k + " / " + p
            for k, p in old
        ]
        lines += [
            "Use reopen JOB " + old[0][0] + ' --why "changed evidence" to revisit dependent work.'
        ]
    k = next_task(d)
    if k:
        lines += [
            "",
            info(d, k),
            "After doing the work, use log JOB "
            + k
            + ' --saw "specific observation" --decide "decision" --file RELATIVE_PATH. Add --defer for a real blocker.',
        ]
    else:
        open_steps = [k for k in d["sequence"] if d["notes"][k]["status"] == "deferred"]
        if open_steps:
            lines.append(
                "OPEN   "
                + ", ".join(open_steps)
                + ". Resolve or disclose each missing part. Use reopen to resume."
            )
        if not open_steps and not old:
            lines.append(
                "Record complete. Confirm the requested result by inspection. This record cannot certify quality or permission."
            )
    return "\n".join(lines)


def prompt(d, root):
    """Make one bounded assignment for another session without attaching actual job media."""
    k = next_task(d)
    need(k, "No next step. Review the handoff or reopen a recorded stage.")
    need(
        not stale(d, root), "Evidence changed. Reinspect the affected steps before sending a task."
    )
    lead = [
        "# Commercial Studio 4 / " + k.title(),
        "Work only on this assignment. Earlier notes are context. Inspect the actual input where available. State anything that remains unverified. Keep private material local. This handoff authorizes no payment, external upload or publication.",
        "## Brief\n\n" + d["brief"],
        "Mode " + d["mode"] + " / " + (", ".join(d["use"]) or "local"),
    ]
    for step in d["sequence"]:
        if step not in d["notes"]:
            continue
        n = d["notes"][step]
        x = step + " [" + n["status"] + "] " + n["observed"] + " → " + n["decision"]
        if n["files"]:
            x += "\n\nLocal files " + ", ".join(f["path"] for f in n["files"])
        lead.append(x)
    if k != "scope":
        page = guide(d, k)
        excerpt = (BASE / page).read_text(encoding="utf-8").strip()
        if k == "premise":
            excerpt = excerpt.partition("\n## 2.")[0]
        elif k == "sequence":
            excerpt = excerpt.partition("\n## 5.")[0]
        elif k == "rough":
            excerpt = "## 4." + excerpt.split("\n## 4.", 1)[1]
        elif k == "voice":
            excerpt = excerpt.partition("\n## 4.")[0]
        elif k == "mix":
            excerpt = "## 4." + excerpt.split("\n## 4.", 1)[1].partition("\n## Try")[0]
        elif d["mode"] == "review":
            excerpt = excerpt.partition("\n## 2.")[0]
        lead += [
            "## Current lesson",
            "Use the relevant parts within the assignment below. Commands refer to the installed skill directory. If those tools are absent, finish independent work and hand off exact remaining operations.",
            re.sub(r"\[([^\]\n]+)\]\((?!https?://)[^()\n]+\)", r"\1", excerpt),
        ]
    task = re.sub(r"\[([^\]\n]+)\]\([^\n()]+\)", r"\1", info(d, k))
    lead += [
        "## Stop after this step",
        task,
        "Report the concrete observation, the resulting decision, the actual files or blocker, and the next operation. Do not mark a proposal as performed.",
        "Commercial Studio 4 · Copyright (c) 2026 MrsHorrid · MIT · https://github.com/MrsHorrid/commercial-studio",
    ]
    return "\n\n".join(lead) + "\n"


def write(path, d, new=False):
    data = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    if new:
        with path.open("x", encoding="utf8") as f:
            f.write(data)
    else:
        with tempfile.NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as fp:
            fp.write(data)
        os.replace(fp.name, path)


def log(d, root, k, saw, decide, files, defer):
    need(
        k == next_task(d),
        "Expected " + str(next_task(d)) + " first. Use reopen to revise earlier work.",
    )
    need(saw.strip() and decide.strip(), "Record a specific observation and its consequence.")
    records = [snapshot(Path(x), root) for x in files]
    if (
        d["mode"] == "produce"
        and k in ("voice", "assembly", "rough", "mix", "delivery")
        and not defer
    ):
        need(records, "Attach the actual work or record the missing capability with --defer.")
    if k == "delivery" and not defer:
        need(not stale(d, root), "Earlier artifacts changed. Review them with reopen first.")
        need(
            any(
                Path(item["path"]).suffix.lower()
                in (".mp4", ".mov", ".mkv", ".webm", ".mxf", ".m4v", ".avi")
                for item in records
            ),
            "Attach the movie with --file, or --defer delivery if only instructions were possible.",
        )
    d["notes"][k] = {
        "observed": saw.strip(),
        "decision": decide.strip(),
        "status": "deferred" if defer else "reviewed",
        "files": records,
    }


def reopen(d, k, why):
    need(k in d["notes"] and why.strip(), "Choose a recorded stage and explain the change.")
    for key in d["sequence"][d["sequence"].index(k) :]:
        if key in d["notes"]:
            d["history"].append(dict(stage=key, why=why, prior=d["notes"].pop(key)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    c = p.add_subparsers(dest="cmd", required=True)
    for key in ("start", "next", "log", "reopen", "handoff", "prompt"):
        a = c.add_parser(key)
        a.add_argument("job", type=Path)
        if key == "prompt":
            a.add_argument("--out", help="Optional new Markdown filename in the job folder.")
        if key == "start":
            a.add_argument("--brief", required=True)
            a.add_argument("--mode", choices=("produce", "pitch", "review"), default="produce")
            a.add_argument("--use", default="")
        if key in ("log", "reopen"):
            a.add_argument("stage", choices=list(LESSONS))
        if key == "log":
            a.add_argument("--saw", required=True)
            a.add_argument("--decide", required=True)
            a.add_argument("--file", action="append", default=[])
            a.add_argument("--defer", action="store_true")
        if key == "reopen":
            a.add_argument("--why", required=True)
    args = p.parse_args()
    try:
        root = args.job.resolve()
        need(not root.is_relative_to(BASE), "Choose a job folder outside this skill.")
        state = root / "run.json"
        need(not state.is_symlink(), "Use a regular run.json.")
        if args.cmd == "start":
            d = initialize(args.brief, args.mode, args.use)
            root.mkdir(parents=True, exist_ok=True)
            write(state, d, True)
        else:
            d = json.loads(state.read_text(encoding="utf-8-sig"))
            need(
                d["version"] == 1 and d["sequence"] == flow(d["mode"], d["use"]),
                "Unexpected run format.",
            )
            if args.cmd == "prompt":
                body = prompt(d, root)
                if args.out:
                    filename = Path(args.out)
                    need(
                        filename.name == args.out
                        and filename.suffix.lower() == ".md"
                        and ":" not in args.out,
                        "Choose a simple new .md name.",
                    )
                    with (root / filename).open("x", encoding="utf-8") as fd:
                        fd.write(body)
                    print("Wrote", args.out, "Review for private information before sharing.")
                else:
                    print(body)
                return
            if args.cmd == "log":
                log(d, root, args.stage, args.saw, args.decide, args.file, args.defer)
                write(state, d)
            if args.cmd == "reopen":
                reopen(d, args.stage, args.why)
                write(state, d)
        print(report(d, root, args.cmd == "handoff"))
    except (ValueError, KeyError, TypeError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
