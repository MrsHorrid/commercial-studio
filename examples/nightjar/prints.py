"""Draw original fictional travel props and split-flap art. No font files are redistributed."""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from math import sin


def build(root, fonts):
    root.mkdir(exist_ok=False, parents=True)

    @lru_cache(maxsize=128)
    def face(f, n):
        return ImageFont.truetype(str(fonts / (f + ".ttf")), n)

    def letters(d, x, y, body, name, size, color, gap=0, align="c", stroke=0):
        font = face(name, size)
        if not gap:
            d.text(
                (x, y),
                body,
                font=font,
                fill=color,
                anchor={"c": "mm", "l": "lm", "r": "rm"}[align],
                stroke_width=stroke,
            )
            return
        width = sum(font.getlength(t) for t in body) + gap * (len(body) - 1)
        x -= width * dict(c=0.5, l=0, r=1)[align]
        for t in body:
            d.text((x, y), t, font=font, fill=color, anchor="lm", stroke_width=stroke)
            x += font.getlength(t) + gap

    def mark(d, x, y, s, color):
        pts = [
            (-98, -21),
            (-24, -19),
            (0, 2),
            (24, -19),
            (98, -21),
            (74, -7),
            (33, -7),
            (0, 26),
            (-33, -7),
            (-74, -7),
        ]
        d.polygon([(x + i * s, y + j * s) for i, j in pts], color)
        for side in (-1, 1):
            d.polygon(
                [(x + side * i * s, y + j * s) for i, j in [(37, -1), (68, -1), (53, 8), (27, 8)]],
                color,
            )
        d.polygon(
            [
                (x + i * s, y + j * s)
                for i, j in [
                    (0, -38),
                    (5, -24),
                    (19, -20),
                    (5, -16),
                    (0, -2),
                    (-5, -16),
                    (-19, -20),
                    (-5, -24),
                ]
            ],
            color,
        )

    for n in range(10):
        p = Image.new("RGB", (850, 1380), "#141d26")
        d = ImageDraw.Draw(p)
        for i in range(3, 1380, 5):
            d.line((0, i, 849, i), fill="#202731", width=1)
        glyph = str(n)
        ff = face("impact", 1285)
        x0, y0, x1, y1 = d.textbbox((0, 0), glyph, font=ff, anchor="ls")
        d.text(
            (425 - (x1 + x0) * 0.5, 690 - (y1 + y0) * 0.5),
            glyph,
            font=ff,
            fill="#fff0cc",
            anchor="ls",
            stroke_width=2,
        )
        p.save(root / f"{n}.png")
    paper = "#FFF0C6"
    ink = "#15243C"
    red = "#C22F1B"
    orange = "#D73F21"
    mid = "#BDA87B"
    art = Image.new("RGB", (1960, 3160), paper)
    d = ImageDraw.Draw(art)
    d.rectangle((0, 0, 1959, 651), fill=red)
    d.rectangle((0, 644, 1959, 672), fill=ink)
    d.rectangle((0, 2070, 1959, 3159), fill=orange)
    mark(d, 980, 156, 2.8, paper)
    letters(d, 980, 419, "Nightjar", "georgiab", 316, paper, stroke=1)
    letters(d, 154, 841, "SLEEPER", "arialbd", 73, red, 14, "l")
    letters(d, 1792, 841, "Nº  3816", "consolab", 70, ink, 2, "r")
    d.line((154, 938, 1795, 938), ink, 9)
    letters(d, 151, 1142, "CITY", "impact", 245, ink, 0, "l")
    letters(d, 1798, 1142, "ALPS", "impact", 245, ink, 0, "r")
    d.line((846, 1144, 1127, 1144), red, 26)
    d.polygon([(1060, 1060), (1060, 1228), (1158, 1144)], red)
    letters(d, 151, 1368, "22:10", "consolab", 103, ink, 4, "l")
    letters(d, 1798, 1368, "06:55", "consolab", 103, ink, 4, "r")
    d.line((154, 1493, 1795, 1493), ink, 9)
    for i, (word, n) in enumerate([("CAR", "03"), ("BERTH", "08"), ("CLASS", "01")]):
        x = 382 + i * 594
        letters(d, x, 1637, word, "arialbd", 58, red, 12)
        letters(d, x, 1810, n, "consolab", 164, ink)
        if i < 2:
            d.line((x + 298, 1581, x + 298, 1908), mid, 5)
    for i in range(39):
        d.rectangle((19 + i * 50, 2000, 46 + i * 50, 2007), ink)
    for i in range(11):
        yy = 2433 + i * 52
        d.line([(x, yy + 38 * sin(x * 0.013 + i * 0.08)) for x in range(0, 1961, 4)], "#E05834", 7)
    letters(d, 151, 2220, "NIGHT SERVICE", "arialbd", 63, paper, 13, "l")
    letters(d, 1802, 2220, "NJ 08", "consolab", 71, paper, 4, "r")
    for rad, width in [(319, 7), (287, 11), (264, 4)]:
        d.ellipse((980 - rad, 2641 - rad, 980 + rad, 2641 + rad), outline=paper, width=width)
    mark(d, 980, 2641, 1.88, paper)
    letters(d, 980, 3063, "SINGLE JOURNEY", "arialbd", 46, paper, 15)
    art.save(root / "Pass.png")
    for key, c in [("Ivory", paper), ("Dark", ink)]:
        logo = Image.new("RGBA", (2420, 920), (0, 0, 0, 0))
        d = ImageDraw.Draw(logo)
        mark(d, 1210, 185, 4.4, c)
        letters(d, 1210, 521, "Nightjar", "georgiab", 508, c)
        logo.save(root / ("Nightjar-" + key + ".png"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fonts", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    build(a.out, a.fonts)
