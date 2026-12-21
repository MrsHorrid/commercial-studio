"""Optional shaping for a single directional line. Keep a licensed font in the local job."""

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.basePen import BasePen
import uharfbuzz as hb
from io import BytesIO


def diff(a, b):
    return [round(u - v, 2) for u, v in zip(a, b)]


class Pen(BasePen):
    def _moveTo(self, p):
        self.v = []
        self.i = []
        self.o = []
        self._lineTo(p)

    def xy(self, p):
        return [round((self.x + p[0]) / 8, 3), round(-(p[1] + self.y) / 8, 3)]

    def _lineTo(self, p):
        self.v.append(self.xy(p))
        self.i.append([0, 0])
        self.o.append([0, 0])

    def _curveToOne(self, a, b, p):
        self.o[-1] = diff(self.xy(a), self.v[-1])
        self._lineTo(p)
        self.i[-1] = diff(self.xy(b), self.v[-1])

    def _closePath(self):
        if self.v[0] == self.v[-1]:
            self.i[0] = self.i[-1]
            self.v.pop()
            self.i.pop()
            self.o.pop()
        if len(self.v) > 1:
            self.paths.append([self.v, self.i, self.o])


def font(path, weight=None):
    f = TTFont(path)
    if weight is not None:
        if "fvar" not in f:
            raise ValueError("Use weight only on variable fonts.")
        axes = {a.axisTag: a for a in f["fvar"].axes}
        if "wght" not in axes or not axes["wght"].minValue <= weight <= axes["wght"].maxValue:
            raise ValueError("Unsupported weight.")
        f = instantiateVariableFont(f, {"wght": weight})
    io = BytesIO()
    f.save(io)
    return f, hb.Font(hb.Face(io.getvalue()))


def draw(word, f, font):
    gs = f.getGlyphSet()
    buf = hb.Buffer()
    buf.add_str(word)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    pen = Pen(gs)
    pen.paths = []
    pen.x = pen.y = 0
    off = 0
    for item, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if item.codepoint == 0:
            raise ValueError("Missing glyph in " + word)
        k = f.getGlyphName(item.codepoint)
        pen.x = off + pos.x_offset
        pen.y = pos.y_offset
        gs[k].draw(pen)
        off += pos.x_advance
    if not pen.paths:
        raise ValueError("No contours available.")
    x, y = zip(*(p for v, i, o in pen.paths for p in v))
    return [min(x), min(y), max(x), max(y), font.face.upem / 8, pen.paths]
