"""Original music, moving perspective and close Foley for Nightjar. Uses only local synthesis."""

import argparse
from pathlib import Path
import wave
import json
import subprocess
import math

import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from edits import events, CUTS

SR = 48000
FPS = 25
N = 18 * SR
T = np.arange(N) / SR
tau = math.tau


def timebase(dur):
    return np.arange(round(SR * dur)) / SR


def tone(f, ph=0):
    return np.sin(tau * f + ph)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def filt(x, low=None, high=None, n=2):
    f = [x for x in (low, high) if x]
    typ = "bandpass" if len(f) == 2 else ("highpass" if low else "lowpass")
    return sosfilt(butter(n, f if len(f) == 2 else f[0], btype=typ, output="sos", fs=SR), x, axis=0)


def norm(v):
    return v / max(0.001, np.max(np.abs(v)))


def noise(t, lo, hi):
    return norm(filt(rng.normal(size=t.shape), lo, hi))


def fade(t, attack, release):
    return (
        np.sin(np.clip(t / attack, 0, 1) * np.pi * 0.5) ** 2
        * np.sin(np.clip((t[-1] - t) / release, 0, 1) * np.pi * 0.5) ** 2
    )


def env(t, points):
    x, y = zip(*points)
    return np.interp(t, x, y)


def put(track, sec, s, level=1.0, pan=0.0):
    start = round(sec * SR)
    i = max(0, -start)
    n = min(len(s), N - start)
    if n <= i:
        return
    pa = np.asarray(pan)
    if pa.ndim > 0:
        pa = pa[i:n]
    signal = s[i:n] * level
    if s.ndim == 2:
        track[start + i : start + n] += signal
        return
    v = (pa + 1) * np.pi / 4
    track[start + i : start + n, 0] += np.cos(v) * signal
    track[start + i : start + n, 1] += np.sin(v) * signal


def stereo_room(x, dur, level, delay=0.031, wood=0.0):
    t = timebase(dur)
    wet = np.zeros_like(x)
    for ch in range(2):
        ir = filt(rng.normal(size=len(t)), 140, 4300 - wood * 1700) * np.exp(-t * (7.6 / dur))
        ir[: round((delay + 0.004 * ch) * SR)] = 0
        for idx, vol in [(21, 0.8), (31, 0.62), (53, 0.37), (98, 0.25), (151, 0.16)]:
            j = round((idx + ch * 3.5) * 0.001 * SR)
            if j < len(ir):
                ir[j] += vol * np.sqrt(len(t)) * 0.035
        ir = ir / max(np.linalg.norm(ir), 0.0001)
        wet[:, ch] = fftconvolve(x[:, ch] * 0.75 + x[:, 1 - ch] * 0.25, ir)[:N]
    return x + wet * level


def key(note, dur=1.39, style="felt"):
    t = timebase(dur)
    f = hz(note)
    mode = {
        "felt": (1, 0.46, 0.23, 0.081, 0.03, 0.024, 0.019, 0.013),
        "bell": (1, 0.21, 0.086, 0.16, 0.07, 0.033, 0.014, 0.014),
        "wood": (1, 0.27, 0.15, 0.059, 0.034, 0.027, 0.011, 0.021),
        "bass": (1, 0.62, 0.29, 0.15, 0.081, 0.04, 0.026, 0.018),
    }[style]
    signal = 0.0
    for j, v in enumerate(mode):
        p = j + 1
        rel = p * np.sqrt(1 + 0.00042 * p * p)
        if style == "bell":
            rel = [1, 2.001, 3.38, 4.003, 5.36, 6.55, 7.16, 11.58][j]
        if style == "wood":
            rel = [1, 1.993, 3.957, 5.15, 6.82, 7.84, 8.75, 9.24][j]
        rate = {"felt": 2.82, "bell": 2.68, "wood": 9.15, "bass": 3.46}[style]
        ph = t * f * rel + (0.03 * p) * (1 - np.exp(-39 * t))
        dy = np.exp(-(rate + 0.58 * j + 0.29 * j * j) * t)
        signal += v * dy * (0.72 * tone(ph) + 0.28 * tone(ph * 1.0021 + 0.039))
    tap = noise(t, 320, 3950) * np.exp(-83 * t)
    return norm(
        (signal + 0.26 * tap)
        * fade(t, 0.0019 if style != "felt" else 0.0042, min(dur * 0.24, 0.32))
    )


def bowed(note, dur, soft=0.78):
    t = timebase(dur)
    x = np.zeros_like(t)
    for i in range(3):
        speed = rng.uniform(4.74, 5.82)
        ph = (
            t * hz(note) * rng.uniform(0.993, 1.0062)
            + rng.random()
            + 0.027 * tone(t * speed + rng.uniform(0.5, 1.72))
        )
        for h in range(1, 6):
            x += tone(ph * h) * h ** (-1.3 - soft * 0.39)
    return norm(
        filt(x, 44, 2140)
        * fade(t, min(dur * 0.36, 0.43), min(dur * 0.35, 0.59))
        * (0.9 + 0.1 * tone(0.96 * t))
    )


def percussion(mode):
    t = timebase(0.42)
    if mode == "low":
        return norm(
            (
                tone(56 * t + 1.21 * (1 - np.exp(-t * 38)))
                + 0.14 * noise(t, 50, 850) * np.exp(-t * 61)
            )
            * np.exp(-t * 14)
            * fade(t, 0.001, 0.11)
        )
    if mode == "tick":
        return norm(
            (noise(t, 6800, 15900) * 0.63 + noise(t, 3600, 8800) * 0.48)
            * np.exp(-t * 54)
            * fade(t, 0.0008, 0.1)
        )
    return norm(
        (noise(t, 2100, 7700) + 0.57 * noise(t, 180, 1050)) * np.exp(-t * 29) * fade(t, 0.001, 0.12)
    )


def music(b):
    # Two-second bars. The cabin loses its pulse, but a familiar rising interval survives the break.
    non = np.zeros((N, 2))
    body = non.copy()
    accent = non.copy()
    tune = non.copy()
    chords = [
        (35, [50, 54, 57, 61]),
        (31, [47, 50, 54, 57]),
        (38, [45, 50, 54, 64]),
        (33, [49, 52, 57, 59]),
        (35, [50, 54, 57, 61]),
        (31, [47, 50, 54, 57]),
        (33, [50, 52, 57, 64]),
        (38, [50, 54, 57, 64]),
        (38, [45, 52, 54, 62]),
    ]
    drum = percussion("low")
    hat = percussion("tick")
    brush = percussion("brush")
    for index, (root, notes) in enumerate(chords):
        start = index * 2.0
        depth = [0.6, 0.53, 0.74, 0.61, 0.84, 0.84, 1.0, 1.23, 0.83][index]
        for j, n in enumerate(notes):
            put(
                body,
                start - 0.13 + j * 0.024,
                bowed(n, 2.69),
                0.075 * depth,
                [-0.53, 0.33, -0.14, 0.48][j],
            )
            if index >= 6 and j in (0, 2):
                put(body, start + j * 0.029, bowed(n + 12, 2.38), 0.036 * depth, 0.32 - j * 0.29)
        for t, q, l, dur in [
            (0, root, 0.218, 1.12),
            (0.78, root + 12, 0.073, 0.39),
            (1.004, root + 7, 0.13, 0.63),
            (1.618, root + 12, 0.117, 0.34),
        ]:
            put(accent, start + t, key(q, dur, "bass"), l)
        for j in range(8):
            time = start + j * 0.25 + (0.015 if j % 2 else 0)
            if j % 2 or j == 2:
                volume = [0.038, 0.073, 0.051, 0.057, 0.1, 0.074, 0.046, 0.081][j]
                put(
                    accent,
                    time + rng.uniform(-0.008, 0.005),
                    key(notes[[0, 2, 3, 1, 3, 0, 1, 2][j]] + 12, 0.47, "wood"),
                    volume,
                    -0.24 if j % 2 else 0.25,
                )
            put(accent, time, hat, (0.021 if j % 2 == 0 else 0.038) * rng.uniform(0.71, 1.18), 0.43)
            if j in (0, 4):
                put(accent, time, drum, 0.139)
            if j in (2, 6):
                put(accent, time + 0.016, brush, 0.088, -0.14)
                put(accent, time + 0.024, brush, 0.047, 0.25)
    for sec, note, level, style in [
        (0.029, 74, 0.13, "bell"),
        (0.305, 69, 0.108, "wood"),
        (0.52, 71, 0.091, "felt"),
        (1.036, 76, 0.158, "bell"),
        (1.742, 78, 0.121, "wood"),
        (2.014, 79, 0.19, "felt"),
        (2.26, 78, 0.104, "felt"),
        (2.772, 74, 0.11, "felt"),
        (3.02, 71, 0.124, "wood"),
        (3.784, 69, 0.075, "wood"),
        (4.003, 66, 0.072, "felt"),
        (4.283, 69, 0.085, "felt"),
        (4.55, 74, 0.13, "felt"),
        (5.015, 78, 0.142, "bell"),
        (6.04, 76, 0.117, "felt"),
        (6.528, 69, 0.088, "felt"),
        (7.043, 71, 0.134, "bell"),
        (8.026, 66, 0.065, "felt"),
        (9.48, 69, 0.089, "felt"),
        (10.543, 74, 0.078, "bell"),
        (10.838, 69, 0.063, "bell"),
        (11.055, 71, 0.108, "bell"),
        (11.957, 76, 0.094, "felt"),
        (12.549, 78, 0.107, "felt"),
        (13.028, 81, 0.106, "felt"),
        (13.773, 83, 0.067, "felt"),
        (14.047, 81, 0.198, "bell"),
        (14.53, 78, 0.167, "felt"),
        (15.02, 76, 0.115, "felt"),
        (15.781, 73, 0.103, "felt"),
        (16.045, 74, 0.165, "bell"),
        (16.092, 69, 0.097, "felt"),
        (16.128, 62, 0.121, "felt"),
    ]:
        put(tune, sec, key(note, 2.09, style), level, rng.uniform(-0.3, 0.33))
    if b:
        accent *= env(
            T,
            [
                (0, 0.81),
                (4.3, 0.83),
                (5.0, 0.59),
                (6.70, 0.57),
                (6.966, 0.38),
                (7.027, 0.008),
                (11.4, 0.01),
                (12.712, 0.17),
                (13.9, 0.12),
                (14.02, 0.83),
                (15.57, 0.71),
                (16.12, 0.25),
                (16.28, 0),
            ],
        )[:, None]
        body *= env(
            T,
            [
                (0, 0.65),
                (5.0, 0.7),
                (6.74, 0.76),
                (7.04, 0.04),
                (8.05, 0.23),
                (9.89, 0.35),
                (11.8, 0.47),
                (12.6, 0.64),
                (13.91, 0.92),
                (14.17, 1.03),
                (16.3, 1.07),
            ],
        )[:, None]
        tune *= env(
            T,
            [
                (0, 0.87),
                (5.18, 0.93),
                (6.84, 0.86),
                (7.04, 0.13),
                (8.02, 0.25),
                (9.33, 0.53),
                (10.27, 0.92),
                (12, 1),
                (16, 1.02),
            ],
        )[:, None]
    else:
        accent *= env(T, [(0, 0.68), (15.81, 0.69), (16.34, 0)])[:, None]
        body *= 0.75
        tune *= 0.85
    # A low string entrance under the view, with the bell interval left unobstructed.
    for j, pitch in enumerate([38, 45, 57, 66, 69]):
        hold = bowed(pitch, 3.66 - j * 0.066, 0.36)
        put(
            body,
            13.834 + j * 0.049,
            hold,
            0.053 if j < 3 else 0.035,
            [-0.2, 0.15, -0.37, 0.39, -0.21][j],
        )
    spread = stereo_room(body + tune, 1.83, 0.304)
    return filt(spread + accent, 30, 15300)


def foley(which):
    b = which == "B"
    offsets = events(which)
    here = {name: start / FPS for start, end, name, _ in CUTS[which]}

    def at(name, f=0):
        return (offsets[name] + f) / FPS

    close = np.zeros((N, 2))
    world = np.zeros_like(close)

    def hit(sec, weight=0.14, pitch=450, body=1, metal=0.4, pan=0, track=None):
        t = timebase(0.51)
        shape = fade(t, 0.0006, 0.072)
        f = pitch * rng.uniform(0.978, 1.031)
        x = tone(t * f) * np.exp(-t * (49 / body)) + 0.55 * tone(2.077 * t * f) * np.exp(-t * 111)
        ring = tone(4.314 * t * f + 0.02) * np.exp(-t * 19.2) + 0.42 * tone(5.61 * t * f) * np.exp(
            -t * 31
        )
        crack = noise(t, 1430, 12350) * np.exp(-t * 165)
        thud = noise(t, 76, 581) * np.exp(-t * (35 / body))
        put(
            close if track is None else track,
            sec,
            norm((x + 0.31 * metal * ring + 1.87 * crack + thud * 0.64) * shape),
            weight,
            pan,
        )

    def breath(track, sec, duration, level, low, high, pan=0, ramp=0.46, grain=0.0):
        t = timebase(duration)
        x = noise(t, low, high) * fade(t, duration * ramp, duration * (1 - ramp))
        if grain:
            x *= 0.75 + grain * np.sin(137 * t + 2.1 * tone(t * 3.05)) + 0.18 * noise(t, 9, 57)
        put(track, sec, x, level, pan)

    def flock(sec, amp, pan):
        for count in range(4):
            t = timebase(0.135)
            start = sec + count * 0.123 + rng.uniform(-0.021, 0.017)
            h = rng.uniform(2060, 2380)
            ph = h * t + 344 * t * t + 8.4 * (1 - np.cos(t * 43.5))
            x = (tone(ph) + 0.19 * tone(ph * 2.013)) * np.exp(-t * 9) * fade(t, 0.036, 0.063)
            put(world, start, x, amp * rng.uniform(0.57, 1), pan)

    for name in ("clock", "alarm"):
        pos = here[name]
        morning = name == "alarm"
        # Repeated flaps have distinct stops and lighter rebounds.
        times = [16, 18, 20, 21] if morning else [13, 18]
        for i, f in enumerate(times):
            pan = -0.42 + i * 0.26 if morning else 0.15 + i * 0.27
            sec = at(name, f)
            w = 0.113 if morning else 0.168
            hit(sec - 0.056, w * 0.55, 650, pan=pan)
            breath(close, sec - 0.03, 0.154, 0.068, 1860, 9460, pan)
            hit(sec + 0.199, w * 1.11, 312, 1.45, 0.33, pan)
            hit(sec + 0.258, w * 0.35, 629, 0.96, 0.35, pan)
        if not morning:
            breath(world, pos - 0.48, 1.83, 0.172, 53, 620, 0, 0.61)
            for i in range(14):
                hit(
                    pos + rng.uniform(0.003, 0.48),
                    rng.uniform(0.022, 0.057),
                    rng.uniform(220, 720),
                    0.75,
                    0.11,
                    rng.uniform(-0.63, 0.64),
                )
    # The sliding pass and two hard metal contacts.
    sec = at("ticket", 35)
    hit(at("ticket", 20), 0.14, 235, 1, 0.44, -0.19)
    breath(close, at("ticket", 8), 0.59, 0.198, 460, 8200, -0.26, 0.61, 0.21)
    breath(close, sec - 0.288, 0.331, 0.144, 144, 3360, 0.12, 0.68)
    hit(sec - 0.012, 0.34, 159, 2.08, 0.51, 0.03)
    hit(sec + 0.022, 0.168, 797, 1.23, 1.07, -0.04)
    hit(sec + 0.65 / 25, 0.14, 269, 0.93, 0.31, -0.11)
    hit(sec + 0.222, 0.136, 416, 0.94, 0.43, 0.22)
    hit(sec + 0.283, 0.089, 689, 1.14, 0.22, 0.36)
    t = timebase(0.36)
    put(
        close,
        sec,
        norm(tone(46 * t + 1.205 * (1 - np.exp(-t * 39))) * np.exp(-t * 11) * fade(t, 0.001, 0.06)),
        0.29,
    )
    for i in range(16):
        breath(
            close,
            sec + rng.uniform(-0.021, 0.067),
            rng.uniform(0.006, 0.039),
            0.083,
            1760,
            11200,
            rng.uniform(-0.26, 0.26),
        )
    # Continuous wheel and air bed. Doppler and a closed window reshape the same recording.
    approach = here["approach"]
    room = here["berth"]
    off = at("berth", 63)
    sweep = here["night"]
    morning = here["alarm"]
    dawn = here["morning"]
    wide = here["summit"]
    wind = noise(T, 44, 296)
    train = 0.49 * wind + 0.204 * noise(T, 344, 1410) + 0.08 * noise(T, 2600, 8830)
    train += 0.106 * tone(T * 61 + 0.38 * tone(0.51 * T)) + 0.039 * tone(
        122 * T + 0.16 * tone(1.82 * T)
    )
    motor = 0.28 * train + 0.15 * noise(T, 29, 98)
    for at_, power in [(approach, 0.92), (sweep, 0.68), (wide, 0.39)]:
        left = at_ - (0.635 if b else 0.061)
        dur = 2.52 if at_ != wide else 3.83
        t = timebase(dur)
        curve = 0.78 * np.tanh((t - dur * 0.5) * 2.33)
        breath(world, left, dur, power * 0.225, 50, 770, curve, 0.5)
        breath(world, left, dur, power * 0.089, 495, 2900, curve, 0.56)
        use = norm(motor[: len(t)]) * fade(t, dur * 0.34, dur * 0.53)
        put(world, left, use, power * 0.259, curve)
    t = timebase(1.66)
    doppler = 1.026 * t - 0.073 * np.log(1 + np.exp((t - 1.029) * 8)) / 8
    horn = np.zeros_like(t)
    for fd, j in [(185.0, 0.71), (277.18, 0.32), (370, 0.19), (554.0, 0.12)]:
        horn += j * tone(doppler * fd + 0.01 * tone(5.81 * t))
    horn *= fade(t, 0.145, 0.81)
    put(world, approach - (0.395 if b else 0.026), horn, 0.087 if b else 0.046, -0.27)
    # Repeated track figures. Across the door the brighter component falls away.
    for strike in np.arange(approach - 0.136, morning, 0.4875):
        for delay, w in [(0, 1), (0.116, 0.62)]:
            t0 = strike + delay
            level = 0.111 if t0 < room or t0 > sweep else (0.038 if t0 < off else 0.021)
            if t0 > sweep:
                level *= 0.53
            hit(t0, level * w, 117, 1.38, 0.15, pan=0.28 * tone(t0 * 1.24), track=world)
            hit(t0 + 0.006, level * 0.43 * w, 352, 1.27, 0.24, pan=-0.22, track=world)
    length = sweep - room + 0.53
    t = timebase(length)
    berth_bed = filt(train[: len(t)], 65, 479) * fade(t, 0.19, 0.49)
    put(world, room - 0.19, berth_bed, 0.205)
    if b:
        breath(close, room - 0.177, 0.267, 0.18, 149, 1161, 0.0, 0.38)
        hit(room - 0.018, 0.164, 208, 1.27, 0.18, 0.05)
    breath(close, room + 0.23, 0.66, 0.054, 132, 3200, -0.38, 0.61, 0.24)
    hit(off - 0.086, 0.044, 1303, 1, 0.97, -0.28)
    hit(off, 0.147, 658, 1.17, 0.5, -0.28)
    hit(off + 0.041, 0.062, 252, 1, 0.18, -0.28)
    if b:
        breath(close, off + 0.265, 0.93, 0.059, 284, 3682, 0.11, 0.38, 0.27)
    # Air and signal as the curtains open and the perspective jumps outside.
    start = at("morning", 15)
    for i in range(9):
        hit(start + i * 0.091, 0.042, 536 - i * 12, 0.56, 0.37, pan=0.12 + i * 0.053)
    breath(
        close,
        start - 0.05,
        1.3,
        0.049,
        316,
        4920,
        np.linspace(0.14, -0.59, round(1.3 * SR)),
        0.45,
        0.18,
    )
    breath(world, dawn - 0.21, 3.23, 0.103, 223, 1171, 0, 0.53)
    flock(dawn + 0.673 if b else dawn + 0.92, 0.027, 0.5)
    flock(wide + 0.54, 0.027, -0.46)
    flock(wide + 1.59, 0.018, -0.21)
    if b:
        breath(world, wide - 0.913, 1.04, 0.168, 35, 531, 0.08, 0.88)
        hit(wide + 0.03, 0.151, 94, 4.5, 0.11, -0.036)
        breath(
            world,
            wide - 0.18,
            1.92,
            0.054,
            1430,
            9190,
            np.linspace(-0.52, 0.62, round(1.92 * SR)),
            0.09,
        )
        hit(16.014, 0.071, 587.33, 1.29, 0.86, 0)
    world = stereo_room(world, 1.52, 0.227)
    close = stereo_room(close, 0.52, 0.193, 0.018, 0.56)
    return filt(world, 28, 16800), filt(close, 39, 17000)


def save(path, x):
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 0.999:
        raise ValueError("Overload in " + str(path))
    with path.open("xb") as fd, wave.open(fd, "wb") as w:
        w.setframerate(SR)
        w.setnchannels(2)
        w.setsampwidth(3)
        ints = np.ascontiguousarray(np.rint(x * (2**23)), dtype="<i4")
        w.writeframes(ints.view("u1").reshape(-1, 4)[:, :3].copy().tobytes())


def meter(audio):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-f",
        "f32le",
        "-ac",
        "2",
        "-ar",
        "48000",
        "-i",
        "pipe:0",
        "-af",
        "loudnorm=I=-16:TP=-2:LRA=9:print_format=json",
        "-f",
        "null",
        "-",
    ]
    result = subprocess.run(
        cmd, input=audio.astype("<f4").tobytes(), capture_output=True, check=True
    )
    output = result.stderr.decode(errors="ignore").split("Parsed_loudnorm")[-1]
    return json.JSONDecoder().raw_decode(output[output.index("{") :])[0]


def mix(folder, which):
    from scipy.ndimage import maximum_filter1d, uniform_filter1d

    global rng
    folder.mkdir(exist_ok=False, parents=True)
    rng = np.random.default_rng(250)
    b = which == "B"
    m = music(b)
    w, f = foley(which)
    stems = {"Music": m * 0.98, "World": w * 0.712, "Close": f * 0.818}
    tail = env(T, [(0, 0.004), (0.017, 1), (17.04, 1), (17.47, 0.72), (17.96, 0.04), (17.999, 0)])[
        :, None
    ]
    bus = sum(stems.values()) * tail
    peak = maximum_filter1d(np.max(abs(bus), axis=1), size=2065)
    control = uniform_filter1d(np.maximum(1.0, peak / 0.275) ** (-0.926), size=995)[:, None]
    meter1 = meter(bus * control)
    gain = 10 ** (min(-16.0 - float(meter1["input_i"]), -1.91 - float(meter1["input_tp"])) / 20.0)
    print(which, "gain", round(gain, 3), flush=True)
    for name in stems:
        stems[name] *= tail * control * gain
        save(folder / (name + ".wav"), stems[name])
    mix = sum(stems.values())
    save(folder / "Mix.wav", mix)
    info = meter(mix)
    print({k: v for k, v in info.items() if k.startswith("input_")}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    for v in CUTS:
        mix(a.out / v, v)
