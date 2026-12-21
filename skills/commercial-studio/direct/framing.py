"""Project a source rectangle into a comp or check moving title boxes before an expensive render."""

from __future__ import annotations
import argparse, json, math
from pathlib import Path


def expect(ok, why):
    if not ok:
        raise ValueError(why)


def pair(value):
    xy = [int(x) for x in value.lower().split("x")]
    if len(xy) != 2 or min(xy) < 1:
        raise argparse.ArgumentTypeError("Use 1080x1920.")
    return xy


def four(value):
    b = [float(n) for n in value.split(",")]
    verify(b)
    return b


def verify(v):
    expect(
        len(v) == 4
        and all(isinstance(x, (float, int)) and math.isfinite(x) for x in v)
        and v[2] > v[0]
        and v[3] > v[1],
        "Need a finite positive box [left,top,right,bottom].",
    )


def box_inside(a, b):
    return a[0] >= b[0] and a[1] >= b[1] and a[2] <= b[2] and a[3] <= b[3]


def place(source, frame, box, window, deg=0, fill=False):
    """AE coordinates. Positive rotation is clockwise with y pointing down. Square pixels only."""
    verify(box)
    verify(window)
    sw, sh = source
    fw, fh = frame
    expect(
        box_inside(box, [0, 0, sw, sh]) and box_inside(window, [0, 0, fw, fh]),
        "Source and target boxes must fit their own images.",
    )
    expect(math.isfinite(deg), "Check rotation.")
    co = math.cos(math.radians(deg))
    si = math.sin(math.radians(deg))
    rx = box[2] - box[0]
    ry = box[3] - box[1]
    ratio = min(
        (window[2] - window[0]) / (abs(co) * rx + abs(si) * ry),
        (window[3] - window[1]) / (abs(si) * rx + abs(co) * ry),
    )
    sx = (box[0] + box[2]) / 2
    sy = (box[1] + box[3]) / 2
    tx = (window[0] + window[2]) / 2
    ty = (window[1] + window[3]) / 2

    def rotate(x, y):
        return ratio * (co * x - si * y), ratio * (si * x + co * y)

    dx, dy = rotate(sw / 2 - sx, sh / 2 - sy)
    px, py = tx + dx, ty + dy
    if fill:
        # Clamp the centre in layer axes so every output corner is over the source.
        cx = co * (px - fw / 2) + si * (py - fh / 2)
        cy = -si * (px - fw / 2) + co * (py - fh / 2)
        sparex = (sw * ratio - abs(co) * fw - abs(si) * fh) / 2
        sparey = (sh * ratio - abs(si) * fw - abs(co) * fh) / 2
        expect(
            min(sparex, sparey) >= -1e-7,
            "No full-frame crop at this angle fits the requested subject. Widen the safe box or show a designed border.",
        )
        cx = max(-sparex, min(sparex, cx))
        cy = max(-sparey, min(sparey, cy))
        px = fw / 2 + co * cx - si * cy
        py = fh / 2 + si * cx + co * cy
    vertices = []
    for x, y in [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]:
        a, b = rotate(x - sw / 2, y - sh / 2)
        vertices.append([round(px + a, 3), round(py + b, 3)])
    x, y = zip(*vertices)
    bounds = [min(x), min(y), max(x), max(y)]
    # Tiny tolerance covers rounding printed to three decimals.
    inside = box_inside(
        bounds, [window[0] - 0.001, window[1] - 0.001, window[2] + 0.001, window[3] + 0.001]
    )
    return {
        "AE_anchor": [sw / 2, sh / 2],
        "AE_position": [round(px, 4), round(py, 4)],
        "rotation_degrees": deg,
        "uniform_scale_percent": round(100 * ratio, 5),
        "highlight_corners": vertices,
        "highlight_bounds": bounds,
        "inside_target": inside,
        "action": "Confirm the settled frame in the render."
        if inside
        else "Edge clamp shifted the subject. Widen the window, show a border, or choose a new frame.",
    }


def at(track, f):
    # Integer frame coordinates are centers, extents are the visible glyphs including stroke.
    keys = track["keys"]
    if f < keys[0][0] or f > keys[-1][0]:
        return None
    x, y, w, h = keys[-1][1:]
    for a, b in zip(keys, keys[1:]):
        if not a[0] <= f <= b[0]:
            continue
        p = (f - a[0]) / (b[0] - a[0])
        if track.get("ease", "smooth") == "smooth":
            p = p * p * (3 - 2 * p)
        x, y, w, h = [i + (j - i) * p for i, j in zip(a[1:], b[1:])]
        break
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def check(plan):
    safe = plan["safe"]
    verify(safe)
    tracks = plan["tracks"]
    expect(
        isinstance(tracks, dict) and 0 < len(tracks) <= 64, "Give each visible item its own track."
    )
    gap = plan.get("gap", 0)
    expect(
        isinstance(gap, (int, float)) and math.isfinite(gap) and gap >= 0, "Invalid minimum gap."
    )
    for k, t in tracks.items():
        expect(
            t.get("ease", "smooth") in ("smooth", "linear"),
            "Use smooth or linear. Bake every frame to check custom curves.",
        )
        keys = t["keys"]
        expect(keys, "No keys for " + k)
        last = -1
        for a in keys:
            expect(
                len(a) == 5
                and type(a[0]) == int
                and last < a[0] < 1000000
                and all(isinstance(n, (int, float)) and math.isfinite(n) for n in a[1:])
                and min(a[3:]) > 0,
                "Use increasing frame, center x, center y, width, height in " + k,
            )
            last = a[0]
    errors = {}

    def hit(k, f):
        spans = errors.setdefault(k, [])
        if spans and spans[-1][1] == f:
            spans[-1][1] = f + 1
        else:
            spans.append([f, f + 1])

    lo = min(t["keys"][0][0] for t in tracks.values())
    hi = max(t["keys"][-1][0] for t in tracks.values())
    expect(hi - lo < 36000, "Check one sequence of less than 36,000 frames at a time.")
    for f in range(lo, hi + 1):
        boxes = []
        for name, t in tracks.items():
            a = at(t, f)
            if a is None:
                continue
            if t.get("check_safe", True) and not box_inside(a, safe):
                hit(name + " outside safe", f)
            for other, b in boxes:
                if other in t.get("allow", []) or name in tracks[other].get("allow", []):
                    continue
                if min(a[2], b[2]) + gap > max(a[0], b[0]) and min(a[3], b[3]) + gap > max(
                    a[1], b[1]
                ):
                    hit(other + " / " + name, f)
            boxes.append((name, a))
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    c = p.add_subparsers(dest="cmd", required=True)
    a = c.add_parser("place")
    a.add_argument("--source", type=pair, required=True)
    a.add_argument("--frame", type=pair, default=[1080, 1920])
    a.add_argument("--box", type=four, required=True)
    a.add_argument("--window", type=four, required=True)
    a.add_argument("--degrees", type=float, default=0)
    a.add_argument("--fill", action="store_true")
    a = c.add_parser("paths")
    a.add_argument("plan", type=Path)
    args = p.parse_args()
    try:
        if args.cmd == "place":
            r = place(args.source, args.frame, args.box, args.window, args.degrees, args.fill)
            print(json.dumps(r, indent=2))
            return int(not r["inside_target"])
        problems = check(json.loads(args.plan.read_text(encoding="utf-8-sig")))
        print(
            json.dumps(
                {
                    "review_intervals_end_excluded": problems,
                    "next": "Review these frames with blur and actual type."
                    if problems
                    else "Inspect the rendered move at phone size. Boxes cannot judge readability.",
                },
                indent=2,
            )
        )
        return int(bool(problems))
    except (OSError, TypeError, ValueError, KeyError, IndexError) as e:
        p.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
