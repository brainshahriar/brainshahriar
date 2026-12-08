# The drawing kit every card uses: colour tokens for both themes, text measurement with the real fonts,
# fonts embedded as subsets (GitHub shows README images without loading outside fonts, so each SVG carries
# the glyphs it draws), and the sticker shapes: dotted board, card with a hard shadow, chip.
import base64
import io
import os
from collections import defaultdict
from contextlib import contextmanager
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------- tokens
# "ink" draws outlines and hard shadows. The six pastels tint cards and chips; "pop" is the one loud accent.
TOKENS = {
    "light": {
        "bg": "#fbf6ee", "card": "#ffffff", "text": "#22201c", "muted": "#66615a", "ink": "#22201c",
        "blue": "#cfe6ff", "green": "#d6f2dc", "amber": "#ffe1b8", "violet": "#e7defc", "teal": "#cdeff0", "rose": "#ffd3cf",
        "pop": "#ff5a36", "on-pop": "#22201c", "go": "#2fbf71", "on-go": "#062b16",
        "screen": "#1e1f33", "on-screen": "#efedff", "on-screen-muted": "#b4b1d6",
    },
    "dark": {
        "bg": "#15172b", "card": "#1f2240", "text": "#f3f1ff", "muted": "#cac9e1", "ink": "#0a0b18",
        "blue": "#24477a", "green": "#1f5a3a", "amber": "#7a4b1c", "violet": "#4a3a80", "teal": "#1b5560", "rose": "#7a2f3b",
        "pop": "#ff7a59", "on-pop": "#15172b", "go": "#4ade80", "on-go": "#062b16",
        "screen": "#0f1022", "on-screen": "#efedff", "on-screen-muted": "#b4b1d6",
    },
}
THEMES = ("light", "dark")

# ----------------------------------------------------------------------------- fonts
FONTS = {  # key: (css family, weight, file)
    "d500": ("SD", 500, "Fredoka-500.ttf"),   # display: headings, numbers, names
    "d600": ("SD", 600, "Fredoka-600.ttf"),
    "d700": ("SD", 700, "Fredoka-700.ttf"),
    "m400": ("SM", 400, "DMMono-400.ttf"),    # mono: labels, captions, the terminal
    "m500": ("SM", 500, "DMMono-500.ttf"),
}
_fonts = {k: TTFont(os.path.join(HERE, "fonts", f)) for k, (_, _, f) in FONTS.items()}
_metrics = {}


def _font_metrics(key):
    if key not in _metrics:
        tt = _fonts[key]
        _metrics[key] = (tt.getBestCmap(), tt["hmtx"], tt["head"].unitsPerEm)
    return _metrics[key]


def text_width(s, font, size):
    cmap, hmtx, upm = _font_metrics(font)
    w = 0
    for ch in s:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.6
    return w * size / upm


def wrap(s, font, size, maxw):
    """Greedy word wrap to maxw px."""
    lines, cur = [], ""
    for word in s.split(" "):
        t = f"{cur} {word}".strip()
        if not cur or text_width(t, font, size) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(s, font, size, maxw, floor):
    """The largest size from size down to floor at which s fits in maxw."""
    while size > floor and text_width(s, font, size) > maxw:
        size -= 0.5
    return size


def _font_b64(key, chars):
    f = TTFont(os.path.join(HERE, "fonts", FONTS[key][2]), recalcTimestamp=False)  # same input, same bytes
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(chars)) + " ")
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def mix(a, b, t):
    """t of colour a over colour b, both #rrggbb."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02x}" for x, y in zip(pa, pb))


# ----------------------------------------------------------------------------- the SVG
class Svg:
    def __init__(self, w, h, theme, label):
        self.w, self.h, self.theme, self.label = w, h, theme, label
        self.c = TOKENS[theme]
        self.parts, self.defs, self.css = [], [], set()
        self.used = defaultdict(set)
        self.overflow = []
        self._n = 0

    def uid(self, prefix):
        self._n += 1
        return f"{prefix}{self._n}"

    def col(self, k):
        return self.c.get(k, k)

    def add(self, s):
        self.parts.append(s)

    @contextmanager
    def rotated(self, deg, cx, cy):
        self.add(f'<g transform="rotate({deg} {cx:.1f} {cy:.1f})">' if deg else "<g>")
        yield
        self.add("</g>")

    def _check(self, s, x, w, anchor):
        left = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
        if left < -0.5 or left + w > self.w + 0.5:
            self.overflow.append(s)

    def text(self, x, y, s, font="d700", size=16, fill="text", anchor="start", extra=""):
        """Draws one line of text; returns its width."""
        self.used[font].update(s)
        w = text_width(s, font, size)
        self._check(s, x, w, anchor)
        fam, wt, _ = FONTS[font]
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{wt}" font-size="{size}" '
                 f'fill="{self.col(fill)}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')
        return w

    def runs(self, x, y, parts, size, font="m400"):
        """One line in several colours: parts is [(text, fill, font or None)]."""
        fam = FONTS[font][0]
        whole = "".join(t for t, _, _ in parts)
        self._check(whole, x, sum(text_width(t, f or font, size) for t, _, f in parts), "start")
        spans = []
        for t, fill, f in parts:
            f = f or font
            self.used[f].update(t)
            spans.append(f'<tspan font-weight="{FONTS[f][1]}" fill="{self.col(fill)}">{escape(t)}</tspan>')
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" xml:space="preserve">{"".join(spans)}</text>')

    def rect(self, x, y, w, h, fill="card", r=0, stroke=None, sw=2, extra=""):
        st = f' stroke="{self.col(stroke)}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{self.col(fill)}"{st} {extra}/>')

    def board(self, outline=True):
        """The page panel behind a card: bg colour with a dot grid."""
        pid = self.uid("dots")
        op = 0.22 if self.theme == "light" else 0.16
        self.defs.append(f'<pattern id="{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
                         f'<circle cx="11" cy="11" r="1.3" fill="{self.col("muted")}" opacity="{op}"/></pattern>')
        self.rect(1, 1, self.w - 2, self.h - 2, "bg", 18, "ink" if outline else None, 2)
        self.rect(2, 2, self.w - 4, self.h - 4, f"url(#{pid})", 17)

    def card(self, x, y, w, h, fill="card", r=18, shadow=4, sw=2, dashed=False):
        """A sticker: a filled, outlined card on a hard ink shadow."""
        if shadow:
            self.rect(x + shadow, y + shadow, w, h, "ink", r)
        self.rect(x, y, w, h, fill, r, "ink", sw, 'stroke-dasharray="7 5"' if dashed else "")

    def chip(self, x, y, label, fill="card", font="m500", size=13, h=26, pad=9, r=7, shadow=0, tcol="text", sw=1.5):
        """A small outlined tag; returns its width."""
        w = text_width(label, font, size) + pad * 2
        if shadow:
            self.rect(x + shadow, y + shadow, w, h, "ink", r)
        self.rect(x, y, w, h, fill, r, "ink", sw)
        self.text(x + w / 2, y + h / 2 + size * 0.35, label, font, size, tcol, "middle")
        return w

    def render(self):
        faces = []
        for key in sorted(self.used):
            fam, wt, _ = FONTS[key]
            faces.append(f"@font-face{{font-family:{fam};font-weight:{wt};"
                         f"src:url(data:font/woff2;base64,{_font_b64(key, self.used[key])}) format('woff2')}}")
        css = "".join(faces) + "".join(sorted(self.css))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'role="img" aria-label="{escape(self.label)}"><title>{escape(self.label)}</title>'
                f'<defs><style>{css}</style>{"".join(self.defs)}</defs>{"".join(self.parts)}</svg>')
