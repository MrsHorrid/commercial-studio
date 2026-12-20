"""Checks for missing decisions. Only a viewer can judge what the film communicates."""
from fractions import Fraction

PHASES = ("concept", "design", "animatic", "rough", "finish")
# Test the premise before buying plates, and test the experience again after editing.
LENSES = {
    "concept": ("premise",),
    "design": ("look", "music"),
    "animatic": ("flow", "mute"),
    "rough": ("first", "product", "motion", "sound"),
    "finish": ("playback", "claims"),
}
PROMPTS = {
    "premise": "Without the product, which discovery, outcome or association disappears?",
    "look": "Do the opening, densest evidence and payoff belong together at the delivery crop?",
    "music": "What did you hear change between arrangements at the reveal?",
    "flow": "Which setup made the payoff necessary at normal speed?",
    "mute": "What did the silent sequence communicate without explanation?",
    "first": "After one unprompted viewing, what do you remember and what would you do next?",
    "product": "What did the product contribute? Name the precise image or sound that proves it.",
    "motion": "What did you follow across the hardest cut? Did the simpler version work better?",
    "sound": "What does the mix alone reveal? Check the quietest line and the main accent.",
    "voice": "Which take or omission makes the change in intention most credible?",
    "reference": "Which comparable moment still trails the reference, and what explains that gap?",
    "plate": "Did the selected take survive a contact, identity, lighting and edit-handle check?",
    "playback": "Which exported revision actually played with picture and sound at delivery size?",
    "claims": "Which source, permissions and offer checks support the intended use of this revision?",
}
ORIGINS = ("self", "model", "viewer", "client")
VERDICTS = ("keep", "revise", "untested", "limited")
BLANKS = {"", "-", "...", "…", "?", "tbd", "none", "todo", "pending", "unknown",
          "n/a", "ok", "pass", "yes", "no", "same", "placeholder"}


def filled(v):
    return isinstance(v, str) and v.strip().casefold() not in BLANKS


def check(ok, message):
    if not ok:
        raise ValueError(message)


def strings(row, keys):
    return [k for k in keys.split() if not filled(row.get(k))]


def tags(values, where):
    check(isinstance(values, list) and all(filled(x) for x in values)
          and len(set(values)) == len(values), f"{where} needs distinct nonblank labels.")
    return values


def template(goal):
    return dict(goal=goal, product="", action="", before="", discovery="", after="",
                removal="unknown", loss="", evidence=[], effect=None, solved_at=None, routes=[],
                chosen="", reference=False, voice=False, generated=False, reviews={})


def timing(p, side):
    if side == "b":
        return p["frames"], Fraction(str(p["fps"]))
    a = p["a"]
    n = a.get("frames", p["frames"])
    r = Fraction(str(a.get("fps", p["fps"])))
    check(type(n) is int and 1 <= r <= 240 and 0 < n <= 86400*r, "Invalid A timebase.")
    return n, r


def check_pairs(p):
    """Both clocks count source frames. An interval is always [in, out)."""
    for k in ("frames", "fps"):
        if k in p["b"]:
            check(str(p["b"][k]) == str(p[k]), f"B uses the master {k}.")
    caps = {k: timing(p, k)[0] for k in ("a", "b")}
    rows = p.get("pairs", [])
    check(isinstance(rows, list), "pairs must be an array")
    names = set()
    for i, r in enumerate(rows, 1):
        check(isinstance(r, dict) and filled(r.get("name")) and r["name"] not in names,
              f"Pair {i} needs a distinct purpose.")
        names.add(r["name"])
        for k in ("a", "b"):
            t = r.get(k)
            check(isinstance(t, list) and len(t) == 2 and all(type(x) is int for x in t)
                  and 0 <= t[0] < t[1] <= caps[k], f"Pair {i} exceeds {k.upper()} or lacks [in, out).")
        for key in ("observation", "transfer", "finding", "test"):
            check(isinstance(r.get(key, ""), str), f"Pair {i} needs text for {key}.")
        check(r.get("decision", "test") in ("open", "keep", "revise", "test"), f"Pair {i} decision.")
    return rows


def creative(p, phase):
    """A record of an observation is never a substitute for the observation itself."""
    check(phase in PHASES, "Unknown review phase.")
    rank = PHASES.index(phase)
    results = []
    beats, n = p["beats"], p["frames"]
    d = p.get("direction", {})
    check(isinstance(d, dict), "direction must be an object")
    rows = check_pairs(p)
    stage = "concept"

    def flag(kind, message, frame=0):
        results.append(dict(kind=kind, frame=frame, name=stage.title(), stage=stage, text=message))

    def need(row, keys, topic, frame=0):
        missing = strings(row, keys)
        if missing:
            flag(topic, "Record " + ", ".join(missing) + " for " + topic + ".", frame)

    def frame(t):
        return type(t) is int and 0 <= t < n

    if not d:
        flag("direction", "Creative review missing. Add direction or use this only as a timing sheet.")
        return results
    goal = d.get("goal")
    check(goal in ("sales", "brand"), "Choose sales or brand in direction.goal.")
    for k in ("reference", "voice", "generated"):
        check(type(d.get(k, False)) is bool, k+" must be true or false.")
    need(d, "product action before discovery after loss", "premise")
    if filled(d.get("before")) and d.get("before", "").strip().casefold() == str(d.get("after","")).strip().casefold():
        flag("change", "The viewer leaves with the same belief. What changes?")
    if d.get("removal") != "breaks":
        flag("removal", "The idea survives removal, or the test is open. Rework what the product contributes.")
    if d.get("solved_at") is not None:
        check(frame(d["solved_at"]), "solved_at must be an absolute frame or null.")
    elif goal=="sales":
        flag("solution", "Mark the earliest frame where the viewer can actually solve the problem in solved_at.")
    routes = d.get("routes", [])
    check(isinstance(routes, list) and all(isinstance(r, dict) for r in routes), "Invalid routes.")
    if not filled(d.get("fixed_by_brief")):
        names, mechanisms = set(), set()
        for r in routes:
            need(r, "name mechanism reason", "routes")
            if not strings(r, "name mechanism reason"):
                names.add(r["name"])
                mechanisms.add(" ".join(r["mechanism"].casefold().split()))
        if len(names) < 3 or len(mechanisms) < 3 or d.get("chosen") not in names:
            flag("routes", "Compare three distinct story mechanisms on one promise and name the chosen route.")
    effect = d.get("effect")
    if effect is not None:
        check(frame(effect), "effect must be an absolute frame.")
    if effect is None:
        flag("payoff", "Mark the frame where the viewer can make the new decision.")
    at = effect if frame(effect) else 0
    if effect is not None and d.get("solved_at") is not None and d["solved_at"]>effect:
        flag("order","The stated consequence lands before the viewer can reach it.",at)
    payoff = next((b for b in beats if b["start"] <= at < b["end"]), {})
    if effect is not None and payoff.get("role") != "payoff":
        flag("payoff", "Put effect on the consequence inside a payoff beat.", at)
    evidence = tags(d.get("evidence", []), "direction.evidence")
    if goal == "sales" and not evidence:
        flag("proof", "The sale needs a visible or audible product result. Name it in direction.evidence.", at)
    if goal == "sales":
        for b in beats:
            if b["role"]=="payoff" and b is not payoff and not (b.get("needs") or
                    (b["basis"]=="recorded" and b.get("shows") and "observed" in b and filled(b.get("witness")))):
                flag("link","An additional payoff needs a source or dependency. If it only repeats the result, treat it as a hold.",b["start"])
    if goal == "brand":
        need(d, "signature return_meaning", "recognition", at)
    # A secondary claim must have an inspected source too, even if it isn't
    # one of the observations that drive the primary payoff.
    for b in beats:
        for label in b.get("needs",[]):
            if b is payoff and label in evidence:
                continue
            earlier=[r for r in beats if r["end"]<=b["start"] and r["basis"]=="recorded"
                     and label in r.get("shows",[])]
            if earlier and not any("observed" in r and filled(r.get("witness")) for r in earlier):
                flag("proof",f"Identify the source range and observation frame for “{label}” before this claim.",b["start"])
    # The time of the actual result matters, even for a single-shot demo.
    for label in evidence:
        proofs = [b for b in beats if b["basis"] == "recorded" and label in b.get("shows", [])]
        if not proofs:
            flag("proof", f"No recorded source demonstrates “{label}”. Verify it or narrow the claim.", at)
            if d.get("solved_at") is not None and d["solved_at"]<at:
                planned=[b["start"] for b in beats if label in b.get("shows",[])]
                if not planned or d["solved_at"]<min(planned):
                    flag("premature", f"Check the paper edit. Is the answer available before the planned “{label}”?",d["solved_at"])
            continue
        before = [b for b in proofs if "observed" in b and filled(b.get("witness")) and b["observed"] <= at]
        if not before:
            candidates=[b for b in proofs if b.get("observed",b["start"])<=at]
            if candidates:
                flag("proof", f"Give the observation frame and source range (witness) for “{label}”.", candidates[0]["start"])
            else:
                flag("order", f"“{label}” appears after the decision it should change.", at)
        if label not in payoff.get("needs", []) and payoff not in before:
            flag("link", f"Identify which payoff uses “{label}” in needs.", at)
        if before and d.get("solved_at") is not None and d["solved_at"] < min(b["observed"] for b in before):
            flag("spoiler", f"The decision is already available before “{label}”. Find a genuine new consequence.", d["solved_at"])
    if not any(b["role"] == "action" for b in beats) and not filled(d.get("action_in_picture")):
        flag("action", "Show the next step or say how it is implicit in the picture.", at)
    if rows or d.get("reference"):
        if not rows:
            flag("reference", "Map benchmark and candidate spans by purpose, each on its own clock.")
        for row in rows:
            need(row, "observation transfer test", "reference", row["b"][0])

    def review(lens):
        r = reviews.get(lens, {})
        check(isinstance(r, dict), f"Invalid review for {lens}.")
        f = r.get("frame", 0)
        check(frame(f), f"Invalid frame for {lens}.")
        status = r.get("status", "untested")
        check(status in VERDICTS, f"Invalid status for {lens}.")
        if status != "keep":
            flag("review", f"{lens} · {status}. {PROMPTS[lens]}", f)
        elif ("frame" not in r or strings(r, "observation") or r.get("by") not in ORIGINS):
            flag("review", f"Missing reviewer type, frame or observed outcome for {lens}.", f)
        if status == "keep" and stage in ("rough", "finish") and r.get("version") != p["version"]:
            flag("stale", f"Check {lens} against this revision.", f)
        if status == "keep" and lens in ("music", "flow", "motion", "sound", "voice"):
            need(r, "alternative result", lens+" comparison", f)

    reviews = d.get("reviews", {})
    check(isinstance(reviews, dict) and all(k in PROMPTS for k in reviews), "Unknown review lens.")
    if d.get("reference") and not filled(d.get("coverage")):
        flag("reference", "Record which parts were watched, sampled or heard.")
    for stage in PHASES[:rank+1]:
        if stage == "design":
            look = d.get("look", {})
            check(isinstance(look, dict), "Invalid look.")
            need(look, "type color material camera light rhythm", "look")
            frames = look.get("frames", [])
            check(isinstance(frames, list) and all(frame(t) for t in frames), "Invalid style frame.")
            if len(set(frames)) < min(3, n):
                flag("look", "Compare opening, busiest evidence and ending frames together in the final crop.")
            for b in beats[1:]:
                if not filled(b.get("join")):
                    flag("join", "Describe what leads attention into this beat or why it breaks.", b["start"])
            if len(beats)>1:
                need(d, "hardest_join control", "transition")
            need(d, "musical_turn", "sound")
        if stage == "animatic":
            need(d, "rough_test", "animatic")
            if d.get("generated"):
                need(d, "plate_brief", "plate")
        if stage == "rough":
            if d.get("voice"):
                review("voice")
            if d.get("generated"):
                review("plate")
            if rows or d.get("reference"):
                review("reference")
                for row in rows:
                    need(row, "finding", "comparison", row["b"][0])
                    if row.get("decision") != "keep":
                        flag("comparison", row["name"] + " still needs a decision or a revision.", row["b"][0])
            first = reviews.get("first", {})
            if isinstance(first, dict) and first.get("by") not in ("viewer", "client", "model"):
                flag("first", "Independent first viewing unavailable. Label the limitation. A self-review cannot replace it.")
            need(d, "recall attribution next_step", "first viewing")
        if stage == "finish":
            for b in beats:
                if b["decision"] in ("open","test"):
                    flag("decision", "Resolve "+b["decision"]+" on "+b["name"]+" or list the limitation.", b["start"])
                if b["basis"] in ("pending", "planned"):
                    flag("unfinished", "Replace the planned beat with an inspected source or illustration.", b["start"])
            need(d, "delivery revision_test", "delivery")
        for lens in LENSES[stage]:
            review(lens)
    return results
