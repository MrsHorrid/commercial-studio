"""Original ear-training exercise. Make a source roll, print its two waveforms and edit by sample."""

import argparse
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from selects import save, render, RATE


def create(root):
    root.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(21)
    sp = RATE // 25

    def damp(sec, fall, hz, amount=0):
        t = np.arange(round(RATE * sec)) / RATE
        return (
            np.sin(2 * np.pi * (t * hz + amount * (1 - np.exp(-t * 31))))
            * (1 - np.exp(-t * 965))
            * np.exp(-fall * t)
        )

    def bell(midi, d):
        hz = 440 * 2 ** ((midi - 69) / 12)
        return sum(
            v * damp(d, k, hz * m, detune)
            for v, k, m, detune in [
                (1, 3.6, 1, 0.007),
                (0.29, 8.8, 2.003, 0.012),
                (0.18, 11, 3.95, 0.005),
                (0.125, 30, 7.4, 0.002),
                (0.096, 40, 11.2, 0.001),
            ]
        )

    def add(out, data, f, n=1):
        a = round(f * sp)
        take = min(len(data), len(out) - a)
        if a < 0 or take < 1:
            raise ValueError(f)
        out[a : a + take] += data[:take] * n

    def turned(x):
        a = x.copy()
        for i, g in [(19, 0.16), (31, 0.12), (53, 0.04), (83, 0.04), (109, 0.035)]:
            k = round(i * 0.001 * RATE)
            a[k:] += x[:-k] * g
        return a

    def stereo(x):
        return np.column_stack([x, x]).astype("f")

    def fade(x, f):
        x[-f:] *= np.linspace(1, 0, f)

    # Two forty-frame windows on one continuous 4-second WAV. The difference is audible.
    good = np.zeros(40 * sp)
    for f, n, v in [(0, 62, 0.37), (5, 69, 0.27), (10, 71, 0.29), (15, 78, 0.318)]:
        add(good, bell(n, 1.1), f, v)
        add(good, damp(0.36, 13, 440 * 2 ** ((n - 81) / 12)), f, 0.125)
    add(good, damp(0.87, 3.6, 146.83), 15, 0.141)
    good = turned(good)
    fade(good, 6100)
    short = good.copy()
    short[18 * sp :] = 0
    fade(short[: 18 * sp], 222)
    roll = np.zeros(100 * sp)
    add(roll, short, 5)
    add(roll, good, 55)
    save(root / "Roll.wav", stereo(roll))
    # Cue-aligned original effects. The lever's attack is at the depressed key.
    fx = np.zeros(357 * sp)

    def scrape(frame, d, g, side, speed=24):
        t = np.arange(round(RATE * d)) / RATE
        wave = rng.normal(0, 1, len(t))
        cloud = np.convolve(wave, np.ones(speed) / np.sqrt(speed), "same")
        env = np.sin(np.pi * t / d) ** 2
        tone = np.sin(2 * np.pi * (430 * t + side * 390 * t * t))
        add(fx, (cloud * 0.55 + tone * 0.15) * env, frame, g)

    def key(f, vol):
        add(
            fx,
            damp(0.22, 35, 97, 2.3)
            + 0.34 * damp(0.22, 49, 364, 0.73)
            + 0.42 * damp(0.22, 90, 2830, 1),
            f,
            vol,
        )
        add(fx, damp(0.081, 54, 909, 0.46), f + 1.27, vol * 0.55)

    def drop(f, vol):
        add(fx, damp(0.46, 8.5, 49, 1.87), f, vol)

    for t in [1, 90, 278]:
        key(t, 0.312)
    for t in [3, 42, 108, 181, 240, 288, 313]:
        drop(t, 0.193)
    for t, d, g, s in [
        (0, 0.72, 0.033, 1),
        (35, 0.47, 0.04, -1),
        (91, 1.78, 0.051, 1),
        (168, 0.74, 0.053, -1),
        (235, 0.81, 0.051, -1),
        (276, 0.68, 0.041, 1),
    ]:
        scrape(t, d, g, s)
    # A spinning capstan, increasing tooth rate, then a separate brake release.
    t = np.arange(45 * sp) / RATE
    phase = np.linspace(0, np.pi, len(t))
    env = np.sin(phase) ** 1.6
    angle = np.cumsum(2 * np.pi / RATE * (19 + 63 * env))
    motor = 0.034 * np.sin(4 * angle) + 0.011 * np.sin(12.07 * angle)
    teeth = np.maximum(np.sin(angle), 0) ** 14
    motor += teeth * (0.04 * np.sin(30 * angle) + 0.022 * np.sin(6 * angle))
    add(fx, motor * env, 91)
    # Short irregular impulses travel with the 17-frame tear front.

    for i in range(131):
        f = 215 + 18 * i / 130 + rng.uniform(-0.28, 0.28)
        l = rng.uniform(0.008, 0.064)
        t = np.arange(round(RATE * l)) / RATE
        z = rng.normal(0, 0.26, len(t))
        z = np.convolve(z, np.hanning(9) / 4, mode="same")
        add(
            fx,
            z * (1 - np.exp(-9200 * t)) * np.exp(-115 * t),
            f,
            rng.uniform(0.12, 0.56) * (0.74 + 0.36 * np.cos(i * 0.28)),
        )
    scrape(214, 0.8, 0.054, -1, 7)
    key(136, 0.13)
    key(63, 0.055)
    key(315, 0.17)
    save(root / "Foley.wav", np.column_stack([fx, turned(fx)]))
    bed = np.zeros_like(fx)
    for f, n, w in [
        (0, 38, 0.064),
        (23, 45, 0.051),
        (87, 35, 0.081),
        (111, 42, 0.047),
        (178, 43, 0.065),
        (197, 50, 0.071),
        (214, 57, 0.061),
        (268, 33, 0.087),
        (282, 45, 0.043),
        (312, 38, 0.075),
        (317, 45, 0.066),
        (321, 54, 0.047),
        (326, 61, 0.031),
    ]:
        add(bed, damp(2, 2.7, 440 * 2 ** ((n - 69) / 12)), f, w)
        add(bed, bell(n + 24, 1.6), f + 0.5, 0.54 * w)
    fade(bed, sp * 8)
    save(root / "Bed.wav", stereo(turned(bed)))
    clips = [
        dict(
            file="Roll.wav",
            track="Archive",
            at=f,
            in_s=a,
            out_s=a + 1.6,
            db=-0.8,
            fade_ms=[0.35, 12],
        )
        for f, a in [(44, 0.2), (140, 2.2), (292, 2.2)]
    ]
    for name, track, level in [("Bed", "Music", 1), ("Foley", "Effects", -2)]:
        clips.append(dict(file=name + ".wav", track=track, at=0, in_s=0, out_s=357 / 25, db=level))
    plan = dict(
        fps=25,
        frames=357,
        clips=clips,
        rides={
            "Music": [
                [0, 0],
                [36, 0],
                [43, -27],
                [77, -27],
                [90, 0],
                [134, 0],
                [139, -27],
                [175, -27],
                [184, 0],
                [220, -2],
                [238, -50],
                [264, -50],
                [272, 0],
                [288, 0],
                [292, -22],
                [309, -22],
                [317, -4],
                [342, 0],
                [357, -30],
            ]
        },
    )
    path = root / "takes.json"
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    render(path, root / "mix")
    intakes = []
    for x in (short, good):
        env = np.sqrt((x.reshape(160, -1) ** 2).mean(axis=1))
        intakes.append([round(float(y), 4) for y in (env / max(env)) ** 0.66])
    (root / "waves.json").write_text(json.dumps(intakes, separators=(",", ":")), encoding="utf-8")
    # The fold at y=1280 is free of ink, even with the wandering fibres.
    sheet = Image.new("RGB", (2000, 2560), "#fff7de")
    d = ImageDraw.Draw(sheet)
    black = "#0a1921"
    amber = "#ff5722"
    green = "#00b9be"

    def text(x, y, s, size, color=black, anchor="lm", weight=0):
        d.text(
            (x, y),
            s,
            font=ImageFont.load_default(size=size),
            anchor=anchor,
            fill=color,
            stroke_width=weight,
            stroke_fill=color,
        )

    for j, line in enumerate([intakes[1], intakes[0]]):
        y = j * 1280
        accent = [green, amber][j]
        text(146, 168 + y, "TAKE", 79, black, weight=2)
        text(1854, 168 + y, ["KEEP", "CUT"][j], 79, black, "rm", 2)
        d.rectangle((140, 253 + y, 1860, 261 + y), black)
        text(137, 561 + y, ["02", "01"][j], 475, black, "lm", 17)
        d.ellipse((1565, 423 + y, 1848, 706 + y), fill=accent)
        if j == 0:
            d.line(
                [(1627, y + 565), (1682, y + 621), (1785, y + 503)],
                fill=black,
                width=34,
                joint="curve",
            )
        else:
            d.rectangle((1619, y + 541, 1795, y + 587), black)
        for k, h in enumerate(line):
            x = 146 + 10.61 * k
            d.rectangle(
                (x, 949 + y - max(3, h * 167), x + 8, 949 + y + max(3, h * 167)),
                accent if k > 61 else black,
            )
        for k in range(41):
            x = 145 + 42.3 * k
            d.line((x, 1140 + y, x, y + (1175 if k % 5 == 0 else 1154)), black, width=5)
    sheet.save(root / "Print.png")
    print("Exercise ready. The two final plays of the long version use the same audio region.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    create(p.parse_args().out)
