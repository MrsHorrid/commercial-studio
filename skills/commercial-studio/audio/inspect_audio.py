"""Local evidence for short ads. Reads existing media. Python 3.10+, NumPy, FFmpeg."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess as sp
import sys

import numpy as np

RATE = 48000
HOP = 480                 # 10 ms
MAX_SECONDS = 300
QUIET = -48.0
GATE = -40.0


def run(args):
    proc = sp.run(args, stdout=sp.PIPE, stderr=sp.PIPE)
    log = proc.stderr.decode("utf-8", errors="replace")
    if proc.returncode:
        raise ValueError(f"{args[0]} failed. {log[-800:]}")
    return proc.stdout, log


def read_track(path):
    if not path.is_file():
        raise ValueError(f"Expected a local media file at {path}")
    path = str(path.resolve())
    raw, _ = run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                  "-show_entries", "stream=channels,duration,start_time,sample_rate",
                  "-of", "json", path])
    streams = json.loads(raw).get("streams", [])
    if not streams:
        raise ValueError(f"No audio track in {path}")
    s = streams[0]
    n = int(s["channels"])
    if n not in (1, 2):
        raise ValueError("Supply a mono or stereo print. Surround downmix requires explicit layout decisions.")
    offset = float(s.get("start_time", 0))
    if abs(offset) > .001:
        raise ValueError(f"Nonzero audio start {offset}s in {path}. Supply aligned zero-start prints.")
    length = float(s["duration"]) if "duration" in s else None
    if length is not None and (length <= 0 or length > MAX_SECONDS):
        raise ValueError("Expected a short print up to 300 seconds.")
    raw, _ = run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path,
                  "-map", "0:a:0", "-t", str(MAX_SECONDS + 1), "-ar", str(RATE),
                  "-f", "f32le", "pipe:1"])
    x = np.frombuffer(raw, "<f4").reshape(-1, n)
    if length:
        count = round(length * RATE)
        if abs(count - len(x)) > RATE * .05:
            raise ValueError(f"Decoded duration differs from metadata by over 50 ms in {path}")
        x = x[:count]     # strip codec padding beyond the presentation duration
    if not HOP <= len(x) <= MAX_SECONDS * RATE or not np.isfinite(x).all():
        raise ValueError(f"Invalid duration or nonfinite samples in {path}")
    return x


def loudness(path, duration):
    _, log = run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path.resolve()),
                  "-map", "0:a:0", "-af", f"atrim=duration={duration:.9f},ebur128=peak=true:framelog=verbose",
                  "-f", "null", "-"])
    summary = log.rsplit("Summary:", 1)[-1]
    out = {}
    for key, label in [("integrated_lufs", "I"), ("range_lu", "LRA"), ("true_peak_dbtp", "Peak")]:
        hit = re.search(r"\b" + label + r":\s+(-?[0-9.]+|-?inf)\s", summary)
        if not hit:
            raise ValueError("FFmpeg EBU R128 summary unavailable. Check the ebur128 filter.")
        val = float(hit[1])
        out[key] = val if math.isfinite(val) else None
    if out["integrated_lufs"] == -70 or duration < .4:
        out["integrated_lufs"] = None   # gate floor or insufficient input
    return out


def rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=np.float64)))


def db(level):
    # floor allows meaningful, finite differences in near-silent clips
    return 20 * np.log10(np.maximum(level, 1e-6))


def envelope(x):
    blocks = x[:(len(x) // HOP) * HOP].reshape(-1, HOP, x.shape[1])
    return db(np.sqrt(np.mean(np.square(blocks), axis=(1, 2), dtype=np.float64)))


def runs(mask, bridge=0, minimum=1):
    """Half-open intervals in analysis windows."""
    edges = np.diff(np.r_[0, np.asarray(mask, dtype=np.int8), 0])
    result = []
    for start, end in zip(np.flatnonzero(edges == 1).tolist(), np.flatnonzero(edges == -1).tolist()):
        if result and start - result[-1][1] <= bridge:
            result[-1][1] = end
        else:
            result.append([start, end])
    return [[i/100, j/100] for i, j in result if j-i >= minimum]


def spans(mask):
    # Fill intra-phrase gaps up to 180 ms. Keep only spans >=80 ms.
    return runs(mask, bridge=18, minimum=8)


def track_stats(x, env):
    stats = {"duration_s": round(len(x)/RATE, 6),
             "channels": x.shape[1],
             "sample_peak_dbfs": round(float(db(np.abs(x).max())), 2),
             "rms_dbfs": round(float(db(rms(x))), 2)}
    if x.shape[1] == 2:
        mono = x.mean(axis=1, keepdims=True)
        active = env > QUIET
        stats.update(mono_delta_db=round(float(db(rms(mono)) - db(rms(x))), 2),
                     mono_loss_over_6db_s=runs(active & (envelope(mono) < env-6), minimum=10))
    return stats


def voice_stats(env, sections, gate=GATE):
    active = env >= gate
    intervals = spans(active)
    masks = np.zeros(len(active), dtype=bool)
    for a, b in intervals:
        masks[round(a*100):round(b*100)] = True
    def part(a, b):
        n = int(masks[a:b].sum())
        return {"range_s": [a/100, b/100], "occupied_s": n/100,
                "occupied_pct": round(100*n/(b-a), 2)}
    boundaries = [0, *sections, len(env)]
    return {"above_gate_s": round(int(active.sum()) / 100, 2),
            "phrases_s": intervals, "breaks_ge_500ms_s": runs(~masks, minimum=50),
            "total": part(0, len(env)), "sections": [part(a, b) for a, b in zip(boundaries, boundaries[1:])]}


def spots(voice, bed):
    """Return the narrowest broadband margins on active 250 ms bins, separated by ~1s."""
    def bins(x):
        size = RATE//4
        y = x[:len(x)//size*size].reshape(-1, size, x.shape[1])
        return db(np.sqrt(np.mean(np.square(y), axis=(1, 2), dtype=np.float64)))
    v, b = bins(voice), bins(bed)
    delta = v - b
    selected = []
    for j in np.argsort(delta):
        if v[j] < -30 or b[j] < QUIET or any(abs(j-k) < 4 for k in selected):
            continue
        selected.append(int(j))
        if len(selected) == 5:
            break
    return [{"range_s": [j/4, (j+1)/4], "voice_minus_bed_db": round(float(delta[j]), 2)}
            for j in selected]


def analyze(tracks, splits=(), cues=(), gate=GATE):
    x = tracks["mix"]
    n = len(x)
    if not math.isfinite(gate) or not -120 < gate <= 0:
        raise ValueError("Supply a voice gate above the -120 dBFS floor and no higher than 0 dBFS.")
    if any(len(v) != n for v in tracks.values()):
        raise ValueError("Tracks have different lengths. Supply aligned, equal-length stems including silence.")
    if any(not math.isfinite(t) or t < 0 or t >= n/RATE for t in [*splits, *cues]):
        raise ValueError("Times must be finite seconds within the mix.")
    sections = [round(t*100) for t in splits]
    ticks = [0, *sections, n//HOP]
    if any(a >= b for a, b in zip(ticks, ticks[1:])):
        raise ValueError("Split points must increase inside the mix at 10 ms resolution.")
    env = {name: envelope(v) for name, v in tracks.items()}
    results = {"method": {"window_ms": 10, "sample_rate_hz": RATE, "db_floor": -120,
                          "quiet_below_dbfs": QUIET, "quiet_minimum_ms": 200,
                          "voice_gate_dbfs": gate, "join_gaps_ms": 180, "minimum_phrase_ms": 80,
                          "intervals": "seconds from zero, end exclusive"},
               "tracks": {k: track_stats(v, env[k]) for k, v in tracks.items()},
               "quiet_mix_s": runs(env["mix"] < QUIET, minimum=20),
               "cue_candidates": []}
    if "voice" in tracks:
        results["voice_activity"] = voice_stats(env["voice"], sections, gate)
        if "music" in tracks and "effects" in tracks:
            bed = tracks["music"] + tracks["effects"]
            results["listen_for_masking"] = spots(tracks["voice"], bed)
            if all(v.shape == x.shape for v in tracks.values()):
                results["mix_minus_stems_rms_dbfs"] = round(float(db(rms(x - (tracks["voice"] + bed)))), 2)
    for t in cues:
        entry = {"cue_s": t}
        if "voice_activity" in results:
            next_voice = next(((a,b) for a,b in results["voice_activity"]["phrases_s"] if b > t), None)
            entry["until_voice_ms"] = max(0, round((next_voice[0]-t)*1000)) if next_voice else None
        for name, values in env.items():
            a, b = max(0, round(t*100)-35), min(len(values), round(t*100)+35)
            j = a + int(np.argmax(values[a:b]))
            entry[name] = ({"window_start_s": j/100, "offset_ms": round(10*j - 1000*t),
                            "rms_dbfs": round(float(values[j]), 2)} if values[j] > QUIET else None)
        results["cue_candidates"].append(entry)
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mix", type=Path)
    for name in ("voice", "music", "effects"):
        p.add_argument("--"+name, type=Path, help="Isolated, time-aligned stem from this mix")
    p.add_argument("--split", action="append", type=float, default=[], help="Voice section boundary in seconds")
    p.add_argument("--cue", action="append", type=float, default=[], help="Compare energy around a known event, in seconds")
    p.add_argument("--voice-gate", type=float, default=GATE, help="Voice activity threshold in dBFS, default -40")
    p.add_argument("--out", type=Path, help="Write a new JSON file instead of stdout")
    args = p.parse_args()
    paths = {k: v for k, v in vars(args).items() if k in ("mix", "voice", "music", "effects") and v}
    try:
        if args.split and not args.voice:
            raise ValueError("--split requires an isolated voice stem")
        if len(set(x.resolve() for x in paths.values())) < len(paths):
            raise ValueError("Each track requires its own source")
        results = analyze({k: read_track(v) for k, v in paths.items()}, args.split, args.cue, args.voice_gate)
        results["tracks"]["mix"].update(loudness(args.mix, results["tracks"]["mix"]["duration_s"]))
        for k, v in paths.items():
            results["tracks"][k]["file"] = v.name
        body = json.dumps(results, ensure_ascii=True, indent=2, allow_nan=False)
        if args.out:
            with args.out.open("x", encoding="utf-8") as f:
                f.write(body+"\n")
        else:
            print(body)
    except (ValueError, OSError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
