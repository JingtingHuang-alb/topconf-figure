"""topconf: draw ICML / NeurIPS / ICRA figures at their final printed size.

Every coordinate, size and line width is in points (1 pt = 1/72 in) and the origin
is the TOP-LEFT corner, so what you type is what is printed: a 7 pt label is 7 pt
on the page, a box that is 60 wide is 60 pt wide. Never scale the saved file.

    from topconf import Fig
    f = Fig("neurips", "full", height=120)
    a = f.box(6, 40, 70, 34, "Encoder", tone="blue")
    b = f.box(110, 40, 70, 34, "Policy", tone="orange")
    f.link(a, b, label="$z_t$")
    f.save("overview.pdf")          # prints the checks; fix what they list

Needs matplotlib >= 3.6 and numpy. If pymupdf or pdftoppm is there, previews are rendered from the saved PDF, so they show what is printed.
"""
from __future__ import annotations
import functools, json, logging, math, os, pathlib, re, shutil, subprocess
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager as _fm
from matplotlib.path import Path as _P
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.transforms import Bbox

__version__ = "0.3.0"
_HERE = pathlib.Path(__file__).resolve().parent
_ICONS = None
logging.getLogger("fontTools").setLevel(logging.ERROR)

__all__ = ["Fig", "Node", "Port", "split", "union", "icons", "use", "panels", "styles", "shades", "errband", "bars", "phase", "tag", "end_labels",
           "note", "logticks", "shared_legend", "finish", "width_in", "accent", "VENUES", "TONES", "LOOKS", "SERIES", "MARKERS", "DASHES", "OURS", "INK", "MUTED", "np", "mpl", "plt"]

# ---------------------------------------------------------------- venues
# Widths in inches. See references/venues.md for where each number comes from.
VENUES = {
    "icml":    dict(col=3.25, full=6.75, caption=9.0, body=10.0),
    "neurips": dict(col=2.65, full=5.50, caption=10.0, body=10.0),
    "icra":    dict(col=3.40, full=7.00, caption=9.0, body=10.0),
}

# ---------------------------------------------------------------- colour
# fill: container or box tint / mid: solid small marks / line: stroke / ink: coloured text
TONES = {
    "blue":   dict(fill="#EAF1FB", mid="#A9C6EE", line="#3F74B8", ink="#1E4274"),
    "orange": dict(fill="#FDF0E3", mid="#F5C08D", line="#CF7420", ink="#7D430C"),
    "green":  dict(fill="#E8F4EB", mid="#A5D3B0", line="#3A8E58", ink="#1E5434"),
    "purple": dict(fill="#F1ECF9", mid="#C8B7E8", line="#7A5BBB", ink="#44307A"),
    "red":    dict(fill="#FCEBEA", mid="#F0AEA9", line="#C8453C", ink="#7C2520"),
    "teal":   dict(fill="#E4F3F3", mid="#97CFD0", line="#26868B", ink="#12494D"),
    "yellow": dict(fill="#FFF7DC", mid="#F6DB85", line="#B98A12", ink="#6A4F07"),
    "gray":   dict(fill="#F3F4F6", mid="#D3D7DD", line="#7B8592", ink="#3A424D"),
    "white":  dict(fill="#FFFFFF", mid="#ECEEF1", line="#5F6976", ink="#23282F"),
}
INK = "#1F2328"        # default text and connector colour
MUTED = "#5B6470"      # secondary text (5.4:1 or better on every pale fill)
# Categorical order for plots: separable in greyscale and under colour-vision deficiency
SERIES = ["#2F6DB5", "#E07B22", "#3A8E58", "#7A5BBB", "#26868B", "#B98A12", "#8A93A0"]
OURS = "#D1383A"
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]
DASHES = ["-", (0, (4, 1.6)), (0, (1.2, 1.2)), (0, (5, 1.4, 1.2, 1.4)), (0, (7, 2)), (0, (3, 1, 1, 1, 1, 1)), "-"]


# ---------------------------------------------------------------- looks
# One visual language per figure, better: per paper. See references/looks.md for when to use which.
LOOKS = {
    "soft": dict(family="sans", math="cm", r=3.0, lw=0.7, group="tint", head="stealth", frame="open", ticks="out"),        # pale rounded modules
    "line": dict(family="sans", math="cm", r=2.0, lw=0.8, group="tint", head="stealth", frame="open", ticks="out"),        # coloured outlines on white
    "tex":  dict(family="serif", math="cm", r=1.2, lw=0.55, group="dashed", head="latex", frame="boxed", ticks="in"),      # the paper's own type, black hairlines
    "flat": dict(family="sans", math="stixsans", r=1.6, lw=0.7, group="tint", head="latex", frame="open", ticks="out"),    # solid blocks with white type
    "mono": dict(family="serif", math="stix", r=0.0, lw=0.7, group="dashed", head="latex", frame="boxed", ticks="in"),     # black, white and two greys
}
# Solid block colours: white 7 pt type on them has at least 4.5:1
FLAT = {"blue": "#2F5F9E", "orange": "#B1530D", "green": "#2B7345", "purple": "#6547A5", "red": "#B3372F", "teal": "#1A6C71", "yellow": "#806006", "gray": "#55606D"}
_CYCLES = {"soft": SERIES, "line": SERIES, "flat": ["#4477AA", "#EE6677", "#228833", "#AA3377", "#CCBB44", "#66CCEE", "#8A93A0"],           # Paul Tol, bright
           "tex": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#4D4D4D"], "mono": ["#000000", "#7A7A7A", "#4D4D4D", "#A6A6A6", "#000000", "#7A7A7A", "#4D4D4D"]}   # Okabe-Ito; greys
_ACCENT = {"mono": "#000000", "tex": "#B2182B", "flat": "#B3372F"}
_NOW = dict(look="soft")


def accent(look=None):
    """The one emphasis colour of a look (the current one by default). styles() gives it to your own method; on a canvas it is f.accent."""
    return _ACCENT.get(look or _NOW["look"], OURS)


def _dress(t, look):
    """A tone as this look draws it. A dict passed by hand is left alone."""
    if isinstance(t, dict): return t
    q = _tone(t)
    if t.startswith("#"): return dict(q, line="#1A1A1A") if look in ("tex", "mono") else q
    if look == "line": return dict(q, fill="#FFFFFF", mid=q["fill"])
    if look == "tex": return dict(q, fill="#FFFFFF" if t in ("white", "gray") else q["fill"], line="#1A1A1A")
    if look == "flat": return q if t == "white" else dict(fill=FLAT[t], mid=q["mid"], line=FLAT[t], ink=q["ink"], on="#FFFFFF", sub="#EEF1F5")
    if look == "mono": return dict(fill="#ECECEC" if t == "gray" else "#FFFFFF", mid="#CFCFCF", line="#000000", ink="#000000")
    return q


def shades(tone="blue", n=3):
    """n steps of one hue from light to dark, for an ORDERED quantity (depth, stiffness, data size). The lightest still reads as a line."""
    t = _tone(tone); a, b, c = (np.array(mpl.colors.to_rgb(t[k])) for k in ("mid", "line", "ink")); lo = a * 0.45 + b * 0.55
    out = []
    for q in np.linspace(0, 1, n) if n > 1 else [0.5]: out.append(mpl.colors.to_hex(lo + (b - lo) * q * 2 if q < 0.5 else b + (c * 0.85 - b) * (q - 0.5) * 2))
    return out


def _tidy(s):
    """mathtext sets a lone star, plus or minus in an index as an operator, with air around it; braces make it a plain mark."""
    return re.sub(r"([\^_])([*+\-])", r"\1{\2}", s) if "$" in s else s


def _lift(s, size, family=None):
    """How far matplotlib raises math in vector files (it rounds the math box up to a whole point)."""
    if "$" not in s: return 0.0
    try:
        from matplotlib.mathtext import MathTextParser
        g = MathTextParser("path").parse(s, 72, _fm.FontProperties(family=family or mpl.rcParams["font.family"][0], size=size)).glyphs
        c = [q[-1] for q in g if 0 <= q[-1] < 1]
        return float(min(c)) if c else 0.0
    except Exception: return 0.0


def _label_ink(c):
    """Text next to a coloured line takes the darker ink of that tone, so that it stays readable."""
    return next((t["ink"] for t in TONES.values() if t["line"].lower() == str(c).lower()), c)


def _tone(t):
    if isinstance(t, dict):
        return t
    if t in TONES:
        return TONES[t]
    if isinstance(t, str) and t.startswith("#"):
        return dict(fill=t, mid=t, line=mpl.colors.to_hex(np.array(mpl.colors.to_rgb(t)) * 0.6), ink=INK)
    raise KeyError(f"unknown tone {t!r}; choose from {sorted(TONES)}, give a fill as '#RRGGBB', or pass a dict(fill,mid,line,ink)")


# ---------------------------------------------------------------- fonts and rc
_SANS = ["Arial", "Helvetica", "Helvetica Neue", "Liberation Sans", "Nimbus Sans", "TeX Gyre Heros", "Noto Sans", "DejaVu Sans"]
_SERIF = ["Times New Roman", "Times", "Liberation Serif", "Nimbus Roman", "TeX Gyre Termes", "STIXGeneral", "DejaVu Serif"]
_MONO = ["Liberation Mono", "Courier New", "Menlo", "Consolas", "DejaVu Sans Mono"]
_CMR = ["Latin Modern Roman", "LM Roman 10", "CMU Serif", "cmr10"]
_CJK = ["Noto Sans CJK SC", "Source Han Sans SC", "Noto Sans SC", "Microsoft YaHei", "PingFang SC", "SimHei", "WenQuanYi Zen Hei", "Noto Sans CJK JP"]


def _have():
    return {f.name for f in _fm.fontManager.ttflist}


def _names(family):
    have = _have(); pool = {"sans": _SANS, "serif": _SERIF, "mono": _MONO, "cm": _CMR + _SERIF}[family]
    return ([n for n in pool if n in have][:1] or ["DejaVu Sans"]) + [n for n in _CJK if n in have][:1]


def use(venue="neurips", family=None, base=7.0, math=None, grid=False, frame=None, look="soft"):
    """Set matplotlib defaults for a results plot at final size. Call before creating axes. look: a key of LOOKS.
    family: 'sans', 'serif' (Times, as in the three templates) or 'cm' (Computer Modern); math: matplotlib's mathtext font set."""
    L = LOOKS[look]; family, math, frame = family or L["family"], math or L["math"], frame or L["frame"]; _NOW["look"] = look
    names = _names(family); boxed = frame == "boxed"; dark = "#1A1A1A" if look in ("tex", "mono") else "#3A424D"
    small = max(6.0, base - 0.5)
    mpl.rcParams.update({
        "font.family": names, "font.size": base, "mathtext.fontset": math, "axes.formatter.use_mathtext": family == "cm",
        "axes.titlesize": base + 0.5, "axes.titleweight": "regular", "axes.titlepad": 4, "axes.labelsize": base,
        "axes.labelpad": 2.2, "xtick.labelsize": small, "ytick.labelsize": small, "legend.fontsize": small,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.5,
        "ytick.minor.width": 0.5, "xtick.major.size": 2.2, "ytick.major.size": 2.2, "xtick.minor.size": 1.3,
        "ytick.minor.size": 1.3, "xtick.major.pad": 2.6 if L["ticks"] == "in" else 2, "ytick.major.pad": 2.6 if L["ticks"] == "in" else 2, "axes.edgecolor": dark,
        "xtick.direction": L["ticks"], "ytick.direction": L["ticks"], "xtick.top": boxed and L["ticks"] == "in", "ytick.right": boxed and L["ticks"] == "in",
        "axes.labelcolor": INK, "text.color": INK, "xtick.color": dark, "ytick.color": dark,
        "xtick.labelcolor": INK, "ytick.labelcolor": INK, "axes.spines.top": boxed,
        "axes.spines.right": boxed, "axes.grid": grid, "grid.color": "#E3E6EA", "grid.linewidth": 0.5,
        "axes.axisbelow": True, "lines.linewidth": 1.2, "lines.markersize": 3.2, "lines.markeredgewidth": 0.0,
        "patch.linewidth": 0.6, "legend.frameon": False, "legend.handlelength": 1.6, "legend.handletextpad": 0.5,
        "legend.columnspacing": 1.1, "legend.borderaxespad": 0.3, "legend.labelspacing": 0.3,
        "axes.prop_cycle": mpl.cycler(color=_CYCLES[look]), "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "figure.dpi": 150, "savefig.dpi": 600, "savefig.bbox": "standard", "savefig.pad_inches": 0,
        "axes.unicode_minus": True, "path.simplify": False, "text.hinting": "no_hinting", "figure.constrained_layout.w_pad": 0.02, "figure.constrained_layout.h_pad": 0.02,
    })
    return names


def width_in(venue, width="full"):
    if isinstance(width, (int, float)):
        return float(width)
    return VENUES[venue][width]


# ---------------------------------------------------------------- geometry
class Port:
    """A point on a box edge with the outward direction there: 'l', 'r', 't' or 'b'."""
    def __init__(self, x, y, side, node=None):
        self.x, self.y, self.side, self.node = x, y, side, node


class Node:
    def __init__(self, x, y, w, h, name="", kind="box"):
        self.x, self.y, self.w, self.h, self.name, self.kind = x, y, w, h, name, kind

    x1 = property(lambda s: s.x + s.w)
    y1 = property(lambda s: s.y + s.h)
    cx = property(lambda s: s.x + s.w / 2)
    cy = property(lambda s: s.y + s.h / 2)

    def port(self, side, frac=0.5):
        """Point on an edge; frac runs left to right or top to bottom."""
        if side == "l": return Port(self.x, self.y + self.h * frac, "l", self)
        if side == "r": return Port(self.x1, self.y + self.h * frac, "r", self)
        if side == "t": return Port(self.x + self.w * frac, self.y, "t", self)
        if side == "b": return Port(self.x + self.w * frac, self.y1, "b", self)
        raise ValueError(side)

    l = property(lambda s: s.port("l"))
    r = property(lambda s: s.port("r"))
    t = property(lambda s: s.port("t"))
    b = property(lambda s: s.port("b"))


def union(items, pad=0):
    """Bounding Node of several nodes. pad: one number or (left, top, right, bottom)."""
    p = (pad,) * 4 if isinstance(pad, (int, float)) else pad
    x0 = min(i.x for i in items) - p[0]; y0 = min(i.y for i in items) - p[1]
    x1 = max(i.x1 for i in items) + p[2]; y1 = max(i.y1 for i in items) + p[3]
    return Node(x0, y0, x1 - x0, y1 - y0, kind="group")


def split(a, b, weights, gap=0.0):
    """Divide [a, b] into len(weights) slots with a gap between them -> [(start, size), ...]."""
    if isinstance(weights, int):
        weights = [1] * weights
    free = (b - a) - gap * (len(weights) - 1)
    out, x = [], a
    for w in weights:
        s = free * w / sum(weights)
        out.append((x, s)); x += s + gap
    return out


def _round_poly(pts, r):
    """Path through pts with every inner corner rounded by radius r."""
    v, c = [pts[0]], [_P.MOVETO]
    for i in range(1, len(pts) - 1):
        p0, p, p1 = map(np.array, (pts[i - 1], pts[i], pts[i + 1]))
        a, b = p0 - p, p1 - p
        la, lb = np.hypot(*a), np.hypot(*b)
        if la < 1e-6 or lb < 1e-6: continue
        q = min(r, la / 2, lb / 2)
        v += [tuple(p + a / la * q), tuple(p), tuple(p + b / lb * q)]
        c += [_P.LINETO, _P.CURVE3, _P.CURVE3]
    v.append(pts[-1]); c.append(_P.LINETO)
    return _P(v, c)


def _rrect(x, y, w, h, r=3.0, corners=(1, 1, 1, 1)):
    """Rounded rectangle path; corners = (top-left, top-right, bottom-right, bottom-left) flags."""
    r = max(0.0, min(r, w / 2, h / 2)); k = 0.5523 * r
    q = [r if c else 0 for c in corners]; z = [k if c else 0 for c in corners]
    v = [(x + q[0], y), (x + w - q[1], y), (x + w - q[1] + z[1], y), (x + w, y + q[1] - z[1]), (x + w, y + q[1]),
         (x + w, y + h - q[2]), (x + w, y + h - q[2] + z[2]), (x + w - q[2] + z[2], y + h), (x + w - q[2], y + h),
         (x + q[3], y + h), (x + q[3] - z[3], y + h), (x, y + h - q[3] + z[3]), (x, y + h - q[3]),
         (x, y + q[0]), (x, y + q[0] - z[0]), (x + q[0] - z[0], y), (x + q[0], y), (x + q[0], y)]
    L, C = _P.LINETO, _P.CURVE4; p = _P(v, [_P.MOVETO, L, C, C, C, L, C, C, C, L, C, C, C, L, C, C, C, _P.CLOSEPOLY]); p._rr = (x, y, w, h, r) if all(corners) else None
    return p


# ---------------------------------------------------------------- the canvas
class Fig:
    """A figure of exact printed width. height is in points."""
    _combing, _parts = False, ()

    def __init__(self, venue="neurips", width="full", height=120, base=7.0, family=None, math=None, bg="white", look="soft", contract=None, source=None, **kw):
        """contract: a file or dict that lists what the figure must show; source: the paper's text. With them, save() also checks the content (topconf_contract.py)."""
        self.fonts = use(venue, family=family, base=base, math=math, look=look, **kw)
        self.venue, self.base, self.look, self.L, self.mono = venue, base, look, LOOKS[look], _names("mono")
        self.W, self.H = width_in(venue, width) * 72, float(height)
        self.fig = plt.figure(figsize=(self.W / 72, self.H / 72), facecolor=bg)
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_xlim(0, self.W); self.ax.set_ylim(self.H, 0)
        self.ax.axis("off"); self.ax.patch.set_alpha(0)
        self.nodes, self.texts, self.links, self.axes, self.groups, self.notes, self.fills, self.thin, self.segs = [], [], [], [], [], [], [], [], []
        self.marks, self.heads, self.kinds = [], [], []                 # icons and bars, arrow heads, and sets of fills that tell kinds apart: only for the checks
        self.flows, self.bound, self.prims, self._mute, self.bg = [], {}, [], False, bg      # who leads to whom, which shapes stand for which part, and every primitive
        self.contract = self.source = None
        if contract is not None or source is not None:
            from topconf_contract import Contract, Source
            self.contract, self.source = Contract.load(contract), Source.load(source)

    # ---- what a drawing means
    def bind(self, id, *things):
        """Say that these shapes are part `id` of the contract; returns the first, so it can wrap a call: enc = f.bind("enc", f.box(...)).
        A box whose label is the part's own name needs no bind(). Use it for parts drawn from several pieces, by icons, images, plots or free shapes."""
        from topconf_contract import _shape
        got = [n for t in things for n in _shape(t)]
        if not got: raise ValueError(f"bind('{id}'): nothing there has a position; pass a Node, or area(x, y, w, h)")
        self.bound.setdefault(id, []).extend(got); return things[0]

    def area(self, x, y, w, h, name=""):
        """An invisible Node around a drawing made of free shapes, to bind() or to link() to. Not checked as a box."""
        return Node(x, y, w, h, name, "area")

    def means(self, a, b, pts=None):
        """An arrow drawn by hand (line, vec, image) that leads from a to b, for the contract check."""
        self.flows.append(dict(a=a, b=b, head="end", pts=pts)); return self

    # ---- low level
    def _t(self, tone): return _dress(tone, self.look)

    accent = property(lambda s: accent(s.look), doc="The emphasis colour of this look.")

    def _pale(self, tone):
        """A tone for containers: always pale, black strokes where the look is black and white."""
        t = _tone(tone)
        return dict(t, line="#1A1A1A", ink="#1A1A1A", fill="#F4F4F4" if self.look == "mono" else t["fill"]) if self.look in ("tex", "mono") and not isinstance(tone, dict) else t

    def _patch(self, path, fc="none", ec="none", lw=0.7, z=2, ls="-", alpha=None, cap="round", join="round", clip=None):
        p = PathPatch(path, facecolor=fc, edgecolor=ec, linewidth=lw if ec != "none" else 0, zorder=z, linestyle=ls,
                      alpha=alpha, capstyle=cap, joinstyle=join)
        self.ax.add_patch(p)
        if self._mute: self._parts.append(p)
        else: self.prims.append(dict(kind="path", path=path, fc=fc, ec=ec, lw=lw if ec != "none" else 0, z=z, ls=ls, alpha=alpha, cap=cap, art=p, clip=clip is not None))
        if fc != "none" and alpha is None: self.fills.append((z, len(self.fills), path.get_extents(), mpl.colors.to_hex(fc)))
        if ec != "none" and lw and lw < 0.499: self.thin.append(lw)
        if clip is not None: p.set_clip_path(clip)
        return p

    def text(self, x, y, s, size=None, color=INK, ha="center", va="center", weight="normal", style="normal", rot=0,
             z=6, box=None, role="text", adv=1.17, mono=False):
        """Place text. Lines are set on fixed baselines, so labels in a row line up whatever letters they hold.
        va: 'center' (optical centre of the capitals), 'top', 'bottom' (baseline of the last line)."""
        size = size or self.base; s = _tidy(str(s)); lines = [(k, size, color, weight) for k in s.split("\n")]
        if rot:
            t = self.ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, fontstyle=style, rotation=rot, zorder=z, linespacing=1.12)
            self.texts.append(dict(ts=[t], s=s, size=size, box=box, role=role, color=color)); self.prims.append(dict(kind="text", x=x, y=y, lines=lines, ha=ha, va=va, rot=rot, z=z, style=style, mono=False, rec=self.texts[-1])); return self.texts[-1]
        return self._lines(x, y, lines, ha, va, style, z, box, role, adv, mono)

    def _lines(self, x, y, lines, ha="center", va="center", style="normal", z=6, box=None, role="text", adv=1.17, mono=False):
        lines = [(_tidy(k[0]), *k[1:]) for k in lines]; cap = 0.716; gaps = [max(p[1], q[1]) * adv for p, q in zip(lines, lines[1:])]; total = cap * lines[0][1] + sum(gaps)
        yb = {"center": y - total / 2, "top": y, "bottom": y - total}[va] + cap * lines[0][1]; ts = []
        for i, (k, sz, c, w) in enumerate(lines):
            if i: yb += gaps[i - 1]
            ts.append(self.ax.text(x, yb + _lift(k, sz), k, fontsize=sz, color=c, ha=ha, va="baseline", fontweight=w, fontstyle=style, zorder=z, **(dict(fontfamily=self.mono) if mono else {})))
        rec = dict(ts=ts, s=" ".join(k[0] for k in lines), size=min(k[1] for k in lines), box=box, role=role, color=lines[0][2])
        self.texts.append(rec); self.prims.append(dict(kind="text", x=x, y=ts[0].get_position()[1], lines=lines, ha=ha, va="baseline", rot=0, z=z, style=style, mono=mono, rec=rec, step=gaps)); return rec

    def _bbox(self, rec):
        r = self.fig.canvas.get_renderer(); inv = self.ax.transData.inverted()
        B = [t.get_window_extent(r).transformed(inv) for t in (rec["ts"] if isinstance(rec, dict) else [rec]) if t.get_text().strip()]
        if not B: return Bbox([[0, 0], [0, 0]])
        return Bbox([[min(min(b.x0, b.x1) for b in B), min(min(b.y0, b.y1) for b in B)], [max(max(b.x0, b.x1) for b in B), max(max(b.y0, b.y1) for b in B)]])

    def measure(self, s, size=None, weight="normal", adv=1.17, mono=False):
        """(width, height) of a label in points; height counts capitals and line steps."""
        size = size or self.base; L = _tidy(str(s)).split("\n"); w = 0
        for k in L:
            t = self.ax.text(0, 0, k or " ", fontsize=size, fontweight=weight, **(dict(fontfamily=self.mono) if mono else {})); w = max(w, abs(self._bbox(t).width)); t.remove()
        return w, 0.716 * size + (len(L) - 1) * adv * size

    # ---- boxes
    def box(self, x, y, w, h, label="", tone="white", sub=None, r=None, size=None, weight="normal", lw=None, ls="-", solid=False,
            icon=None, icon_size=None, icon_pos="left", color=None, line=True, z=3, name=None, pad=4.0, shadow=False, align="center", corners=(1, 1, 1, 1), fill=None):
        """A module box. w='auto' fits the label. solid=True uses the mid tone. sub: second line, smaller and muted.
        fill: any colour instead of the tone's own; use fill="white" on a band of the same tone, where the box would vanish."""
        t = self._t(tone); size = size or self.base; r = self.L["r"] if r is None else r; lw = self.L["lw"] if lw is None else lw
        if fill: t = dict(t, fill=fill, mid=fill, on=INK, sub=MUTED)
        elif solid and self.look != "flat": t = dict(t, on=INK, sub=MUTED)
        elif solid: t = dict(t, mid=t["fill"])
        isz = icon_size or size * 1.75
        if w == "auto":
            tw = max(self.measure(label, size, weight)[0] if label else 0, self.measure(sub, size - 0.5)[0] if sub else 0)
            w = tw + 2 * pad + ((isz + 3) if icon and icon_pos == "left" else 0)
        n = Node(x, y, w, h, name or label.replace("\n", " "), "box")
        if shadow:
            self._patch(_rrect(x + 0.8, y + 1.0, w, h, r), fc="#000000", z=z - 0.1, alpha=0.10)
        self._patch(_rrect(x, y, w, h, r, corners), fc=t["mid"] if solid else t["fill"], ec=t["line"] if line else "none", lw=lw, z=z, ls=ls)
        self.nodes.append(n)
        col = color or t.get("on", INK); L = [(k, size, col, weight) for k in label.split("\n")] if label else []
        if sub: L += [(k, size - 0.5, t.get("sub", MUTED), "normal") for k in sub.split("\n")]
        cx, cy = n.cx, n.cy
        if icon:
            if icon_pos == "left":
                tw = max([self.measure(k[0], k[1], k[3])[0] for k in L] or [0]); tot = isz + (3 + tw if tw else 0)
                ix = cx - tot / 2 if align == "center" else x + pad
                self.icon(icon, ix, cy - isz / 2, isz, color=t.get("on", t["line"]), z=z + 1); cx = ix + isz + 3 + (tw / 2 if align == "center" else 0)
            else:
                lh = 0.716 * L[0][1] + sum(max(p[1], q[1]) * 1.17 for p, q in zip(L, L[1:])) if L else 0
                top = cy - (isz + (3.2 if L else 0) + lh) / 2
                self.icon(icon, n.cx - isz / 2, top, isz, color=t.get("on", t["line"]), z=z + 1); cy = top + isz + 3.2 + lh / 2
        elif align != "center": cx = x + pad
        if L: self._lines(cx, cy, L, ha="center" if align == "center" else "left", z=z + 2, box=n)
        return n

    def stack(self, x, y, w, h, label="", n=3, dx=2.4, dy=2.4, **kw):
        """Several offset copies behind a box: a batch, an ensemble, video frames."""
        t = self._t(kw.get("tone", "white")); r = kw.get("r") if kw.get("r") is not None else self.L["r"]; z = kw.get("z", 3)
        if kw.get("fill"): t = dict(t, fill=kw["fill"])
        for i in range(n - 1, 0, -1):
            self._patch(_rrect(x + i * dx, y - i * dy, w, h, r), fc=t["fill"], ec="#FFFFFF" if self.look == "flat" else t["line"], lw=kw.get("lw") or self.L["lw"], z=z - 0.05 * i)
        b = self.box(x, y, w, h, label, **kw)
        b.x, b.y, b.w, b.h = x, y - (n - 1) * dy, w + (n - 1) * dx, h + (n - 1) * dy; b.front = (x, y, w, h)
        cy0 = y + h / 2; b.port = lambda side, frac=None, _b=b: Node.port(_b, side, frac if frac is not None else ((cy0 - _b.y) / _b.h if side in "lr" else (x + w / 2 - _b.x) / _b.w))
        return b

    def rect(self, x, y, w, h, fill="none", line="none", lw=0.7, r=0.0, z=4, ls="-"):
        """A plain rectangle for small schematic drawings. It is not a box: no checks, no ports."""
        self._patch(_rrect(x, y, w, h, r), fc=fill, ec=line, lw=lw, z=z, ls=ls)

    def block(self, x, y, label, sub=None, size=None, ha="left", va="center", color=INK, weight="normal", box=None, z=5):
        """A label with muted, half a point smaller lines under it, set as one block. Lines are separated by newlines."""
        size = size or self.base
        return self._lines(x, y, [(k, size, color, weight) for k in label.split("\n")] + [(k, size - 0.5, MUTED, "normal") for k in (sub.split("\n") if sub else [])], ha, va, box=box, z=z)

    def sheet(self, x, y, w, h, label="", sub=None, tone="gray", copies=1, ear=5.0, pad=6.0, fill="white", va="center", lw=0.7, step=2.4, name=None, size=None):
        """A document: square corners, folded at the top right, text flush left. copies: sheets in the pile (they rise to the upper right).
        va='top' starts the text at the top and leaves the rest of the page free. (x, y, w, h) is the front sheet; ports sit on its centre lines."""
        t = self._t(tone); d = step * (copies - 1)
        for i in range(copies - 1, 0, -1): self._patch(_rrect(x + step * i, y - step * i, w, h, 0), fc=fill, ec=t["line"], lw=lw, z=3 - 0.05 * i)
        self._patch(_P([(x, y), (x + w - ear, y), (x + w, y + ear), (x + w, y + h), (x, y + h), (x, y)], [1, 2, 2, 2, 2, 79]), fc=fill, ec=t["line"], lw=lw, z=3)
        self._patch(_P([(x + w - ear, y), (x + w - ear, y + ear), (x + w, y + ear), (x + w - ear, y)], [1, 2, 2, 79]), fc=t["mid"], ec=t["line"], lw=lw, z=3.1)
        if label or sub: self.block(x + pad, y + h / 2 if va == "center" else y + pad - 2.0, label, sub, size, "left", va, box=Node(x, y, w, h))
        n = Node(x, y - d, w + d, h + d, name or label.replace("\n", " ") or "sheet", "box"); n.front = Node(x, y, w, h); self.nodes.append(n)
        if d: n.port = lambda side, frac=None, _n=n: Node.port(_n, side, frac if frac is not None else ((y + h / 2 - _n.y) / _n.h if side in "lr" else (x + w / 2 - _n.x) / _n.w))
        return n

    def cells(self, box, names, centers=None, size=None, foot=7.8):
        """Compartments of a container: a caption near its lower edge under each centre, free room for a small drawing above it.
        Returns {name: Node}. Each Node spans the container's height, so link() can start at its top or bottom edge; .art is the centre of the free room."""
        size = size or self.base - 0.5; c = [box.x + box.w * (i + 0.5) / len(names) for i in range(len(names))] if centers is None else list(centers); out = {}
        half = min([b - a for a, b in zip(c, c[1:])] or [box.w]) / 2 - 1
        for k, cx in zip(names, c):
            n = Node(cx - half, box.y, 2 * half, box.h, k, "box"); n.art = (cx, (box.y + box.y1 - foot - 0.5 * size) / 2); out[k] = n
            self.text(cx, box.y1 - foot, k, size, box=box)
        return out

    def group(self, items, title="", tone="gray", style=None, pad=(7, 7, 7, 7), r=None, title_pos="tl", size=None, weight="bold", lw=0.7, z=0.5, title_color=None):
        """Container behind items. style: 'tint' (pale fill, no stroke), 'line' (tint + stroke) or 'dashed' (no fill)."""
        size = size or self.base; t = self._pale(tone); style = style or self.L["group"]; r = self.L["r"] + 2 * (self.L["r"] > 0) if r is None else r
        items = items if isinstance(items, (list, tuple)) else [items]
        p = list((pad,) * 4 if isinstance(pad, (int, float)) else pad)
        if title and title_pos in ("tl", "tc"): p[1] += size + 3.0
        g = union(items, tuple(p)); g.name = title or "group"
        fc = "none" if style == "dashed" else t["fill"]
        ec = "none" if style == "tint" else t["line"]
        self._patch(_rrect(g.x, g.y, g.w, g.h, r), fc=fc, ec=ec, lw=lw, z=z, ls=(0, (3.2, 2.0)) if style == "dashed" else "-", cap="butt")
        self.groups.append(g)
        if title:
            c = title_color or t["ink"]
            if title_pos == "tl": self.text(g.x + 5.5, g.y + 3.8 + size / 2, title, size, c, ha="left", weight=weight, role="title")
            elif title_pos == "tc": self.text(g.cx, g.y + 3.8 + size / 2, title, size, c, weight=weight, role="title")
            elif title_pos == "above": self.text(g.cx, g.y - 4.0 - size / 2, title, size, c, weight=weight, role="title")
            elif title_pos == "below": self.text(g.cx, g.y1 + 4.0 + size / 2, title, size, c, weight=weight, role="title")
        return g

    def cylinder(self, x, y, w, h, label="", tone="gray", size=None, lw=0.7, z=3, sub=None):
        """Database, replay buffer or memory."""
        t = self._t(tone); e = min(5.0, h * 0.18); k = 0.5523
        a, b = w / 2, e / 2; cx = x + a; top, bot = y + b, y + h - b
        body = _P([(x, top), (x, bot), (x, bot + k * b), (cx - k * a, y + h), (cx, y + h), (cx + k * a, y + h), (x + w, bot + k * b), (x + w, bot), (x + w, top), (x, top)],
                  [1, 2, 4, 4, 4, 4, 4, 4, 2, 79])
        self._patch(body, fc=t["fill"], ec=t["line"], lw=lw, z=z)
        lid = _P([(x, top), (x, top - k * b), (cx - k * a, y), (cx, y), (cx + k * a, y), (x + w, top - k * b), (x + w, top), (x + w, top + k * b), (cx + k * a, top + b), (cx, top + b), (cx - k * a, top + b), (x, top + k * b), (x, top)],
                 [1] + [4] * 12)
        self._patch(lid, fc=t["mid"], ec=t["line"], lw=lw, z=z + 0.1)
        n = Node(x, y, w, h, label.replace("\n", " "), "box"); self.nodes.append(n)
        sz = size or self.base; L = [(k, sz, t.get("on", INK), "normal") for k in label.split("\n") if k] + [(k, sz - 0.5, t.get("sub", MUTED), "normal") for k in (sub or "").split("\n") if k]
        if L: self._lines(cx, y + e + (h - e) / 2, L, box=n, z=z + 2)
        return n

    def bubble(self, x, y, w, h, label="", tone="blue", tail="l", size=None, z=3, align="left", pad=4.5):
        """Speech bubble for prompts and replies. tail: 'l' or 'r' (which bottom corner points out)."""
        t = self._t(tone); r, k, y1 = 4.0, 4.0 * 0.4477, y + h; L, C = _P.LINETO, _P.CURVE4
        v = [(x + r, y), (x + w - r, y), (x + w - k, y), (x + w, y + k), (x + w, y + r), (x + w, y1 - r), (x + w, y1 - k), (x + w - k, y1), (x + w - r, y1),
             (x + 6, y1), (x - 3.2, y1), (x, y1 - 7.5), (x, y + r), (x, y + k), (x + k, y), (x + r, y), (x + r, y)]
        if tail == "r": v = [(2 * x + w - p, q) for p, q in v]
        self._patch(_P(v, [_P.MOVETO, L, C, C, C, L, C, C, C, L, L, L, L, C, C, C, _P.CLOSEPOLY]), fc=t["fill"], ec=t["line"], lw=0.7, z=z)
        n = Node(x, y, w, h, label.replace("\n", " ")[:30], "box"); self.nodes.append(n)
        if label: self.text(x + pad if align == "left" else n.cx, n.cy, label, size, ha=align, box=n)
        return n

    # ---- cards, stages and status chips (the quiet "paper card" look)
    def band(self, x, y, w, h, title="", desc=None, tone="gray", style=None, number=None, size=None, r=None, z=0.5, edge=False):
        """Stage container placed by hand: pale fill, bold title, muted descriptor on the same line. edge=True adds a coloured left bar."""
        t = self._pale(tone); style = style or self.L["group"]; r = self.L["r"] + 2 * (self.L["r"] > 0) if r is None else r; size = size or self.base + 0.5; n = Node(x, y, w, h, title or "band", "group"); self.groups.append(n)
        fc = "none" if style == "dashed" else t["fill"]; ec = "none" if style == "tint" else t["line"]
        p = self._patch(_rrect(x, y, w, h, r), fc=fc, ec=ec, lw=0.7, z=z, ls=(0, (3.2, 2.0)) if style == "dashed" else "-", cap="butt")
        if edge: self.ax.add_patch(Rectangle((x, y), 1.8, h, facecolor=t["line"], edgecolor="none", zorder=z + 0.1, clip_path=(p.get_path(), p.get_transform())))
        tx, ty = x + 7, y + 5.5 + size * 0.36
        if number is not None: self.badge(tx + 4.2, ty, number, "gray" if tone == "white" else tone, r=4.4); tx += 12.5
        if title:
            self.text(tx, ty, title, size, t["ink"], ha="left", weight="bold", role="title")
            if desc: self.text(tx + self.measure(title, size, "bold")[0] + 5, ty, desc, self.base - 0.5, MUTED, ha="left", role="desc")
        return n

    def card(self, x, y, w, h, title="", body=None, number=None, tone="white", size=None, r=3.0, z=2, lw=0.5, pad=5.0, line="#CDD3DB", name=None):
        """White card with a hairline border: bold title at the top left, muted body below it. Leaves the rest empty for drawings."""
        size = size or self.base; t = self._t(tone); n = Node(x, y, w, h, name or title.replace("\n", " ") or "card", "box"); self.nodes.append(n)
        self._patch(_rrect(x, y, w, h, r), fc=t["fill"], ec=line if tone == "white" else t["line"], lw=lw, z=z)
        tx, ty = x + pad, y + pad + 0.36 * size + 0.6
        if number is not None: self.badge(tx + 3.4, ty, number, "gray", r=3.8, size=max(6.0, size - 1.0)); tx += 10
        L = title.split("\n") if title else []
        if L: self._lines(tx, y + pad + 0.6, [(k, size, INK, "bold") for k in L], ha="left", va="top", z=z + 2, box=n)
        if body: self._lines(x + pad, y + pad + 0.6 + (len(L) * size * 1.17 + 2.2 if L else 0), [(k, size - 0.5, MUTED, "normal") for k in body.split("\n")], ha="left", va="top", z=z + 2, box=n)
        return n

    def chip(self, x, y, label, tone="green", icon=None, size=None, h=None, anchor="l", z=4, solid=False, weight="bold", dashed=False):
        """Pill for a status, a tag or a rate. (x, y) is the middle of its left edge (anchor 'l'), its centre ('c') or its right edge ('r')."""
        size = size or self.base - 0.5; t = self._t(tone); h = h or size * 1.75; ic = size * 1.05 if icon else 0
        w = self.measure(label, size, weight)[0] + (ic + 2.0 if icon else 0) + h * 0.95; x0 = {"l": x, "c": x - w / 2, "r": x - w}[anchor]
        self._patch(_rrect(x0, y - h / 2, w, h, h / 2), fc=t["line"] if solid else t["fill"], ec="none" if solid else t["line"], lw=0.6, z=z, ls=(0, (2.4, 1.6)) if dashed else "-", cap="butt")
        n = Node(x0, y - h / 2, w, h, label, "box"); self.nodes.append(n); c = "#FFFFFF" if solid else t.get("on", t["ink"])
        if icon: self.icon(icon, x0 + h * 0.42, y - ic / 2, ic, color=c, z=z + 1)
        self.text(x0 + h * 0.47 + (ic + 2.0 if icon else 0), y, label, size, c, ha="left", weight=weight, box=n, z=z + 1)
        return n

    def caps(self, x, y, s, size=None, color=MUTED, ha="left", track=0.55, weight="bold"):
        """Small letter-spaced capitals for a column heading. track: extra points between letters."""
        size = size or max(6.0, self.base - 1.0); s = s.upper(); ws = [self.measure(k, size, weight)[0] if k.strip() else size * 0.30 for k in s]
        W = sum(ws) + track * (len(s) - 1); cx = {"left": x, "center": x - W / 2, "right": x - W}[ha]; ts = []
        for k, w in zip(s, ws):
            if k.strip(): ts.append(self.ax.text(cx, y + 0.358 * size, k, fontsize=size, color=color, ha="left", va="baseline", fontweight=weight, zorder=6))
            cx += w + track
        self.texts.append(dict(ts=ts, s=s, size=size, box=None, role="caps", color=color)); return W

    def rate(self, x, y, s, tone="green", size=None):
        """Update rate or timing next to a module ('200 Hz'): (x, y) is its centre."""
        return self.chip(x, y, s, tone, size=size or max(6.0, self.base - 1.0), anchor="c", weight="normal")

    # ---- small pieces
    def tokens(self, x, y, n, size=None, gap=1.4, tone="blue", labels=None, vertical=False, fade=None, r=1.0, z=4, lw=0.5, ellipsis=None, width=None, pad=2.5, marks=None, weight="normal"):
        """A row (or column) of token cells. tone may be a list, one per cell, to colour them by kind: accepted, rejected, new.
        n: a number of squares (size 6), or a list of words: each cell is then as wide as its word plus `pad` on both sides, or `width` wide, and `size` (10.5) high.
        labels: one or two letters per square; give size 9 or more. marks: 'check', 'x' or None per cell, so that the kinds still differ in grey.
        ellipsis: index drawn as three dots. Returns a Node around them; its .cells are the Nodes of the tokens, in order."""
        words = None if isinstance(n, (int, np.integer)) else [str(q) for q in n]; n = n if words is None else len(words); h = size or (6.0 if words is None else 10.5)
        fs = min(self.base, h * 0.72) if words is None else self.base - 0.5; pick = lambda q, i: q[i % len(q)] if isinstance(q, (list, tuple)) else q; out = []; px, py = x, y; kinds = {}
        for i in range(n):
            w = h if words is None else width or self.measure(words[i], fs, pick(weight, i))[0] + 2 * pad + (8.5 if marks else 0)
            if ellipsis is not None and i == ellipsis:
                for k in (-1, 0, 1):
                    ox, oy = (0, k * h * 0.28) if vertical else (k * h * 0.28, 0)
                    self.dot(px + w / 2 + ox, py + h / 2 + oy, 0.55, MUTED, z=z)
            else:
                t = self._t(pick(tone, i)); fc = t["fill"] if pick(tone, i) == "white" else t["mid"]; mk = marks[i] if marks else None; c = Node(px, py, w, h, words[i] if words else "token", "token"); out.append(c); kinds[str(pick(tone, i))] = (fc, mk)
                self._patch(_rrect(px, py, w, h, r), fc=fc, ec=t["line"], lw=lw, z=z, alpha=None if fade is None else fade[i])
                if words and words[i]: self.text(px + max(pad, 2.0) + 1.5 if marks else c.cx, c.cy, words[i], fs, ha="left" if marks else "center", weight=pick(weight, i), z=z + 1, box=c)
                elif labels and not words: self.text(c.cx, c.cy, labels[i], fs, z=z + 1, box=c)
                if mk: q = min(7.2, h * 0.9); self.icon(mk, (px + w - q - 1.8) if words else c.cx - q / 2, c.cy - q / 2, q, color=t["ink"], lw=0.9, z=z + 1)
            if vertical: py += h + gap
            else: px += w + gap
        g = union(out); g.name = "tokens"; g.kind = "box"; g.cells = out; self.nodes.append(g); self.kinds.append(kinds)
        return g

    def matrix(self, x, y, M, cell=5.0, cmap=None, vmin=None, vmax=None, edge="white", lw=0.5, z=4, frame=True):
        """A small matrix or attention map drawn from real or schematic values."""
        M = np.asarray(M, float); vmin = np.nanmin(M) if vmin is None else vmin; vmax = np.nanmax(M) if vmax is None else vmax
        cmap = cmap or ("Greys" if self.look == "mono" else "Blues"); cm = mpl.colormaps[cmap] if isinstance(cmap, str) else cmap
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                c = cm(0.0 if vmax == vmin else (M[i, j] - vmin) / (vmax - vmin))
                self.ax.add_patch(Rectangle((x + j * cell, y + i * cell), cell, cell, facecolor=c, edgecolor=edge, linewidth=lw, zorder=z))
        n = Node(x, y, M.shape[1] * cell, M.shape[0] * cell, "matrix", "box"); self.nodes.append(n)
        if frame: self.ax.add_patch(Rectangle((x, y), n.w, n.h, facecolor="none", edgecolor="#7B8592", linewidth=0.5, zorder=z + 0.1))
        return n

    def cuboid(self, x, y, w, h, d=5.0, tone="blue", z=3, lw=0.6, label="", size=None):
        """Feature volume in oblique projection."""
        t = self._t(tone); a, b = d * 0.75, d * 0.55
        if self.look == "flat": t = dict(t, mid=t["fill"], fill=t["mid"], line="#FFFFFF")
        side = mpl.colors.to_hex(np.array(mpl.colors.to_rgb(t["mid"])) * (0.90 if self.look != "flat" else 0.72))
        self._patch(_P([(x + w, y), (x + w + a, y - b), (x + w + a, y + h - b), (x + w, y + h), (x + w, y)], [1, 2, 2, 2, 79]), fc=side, ec=t["line"], lw=lw, z=z)
        self._patch(_P([(x, y), (x + a, y - b), (x + w + a, y - b), (x + w, y), (x, y)], [1, 2, 2, 2, 79]), fc=t["fill"], ec=t["line"], lw=lw, z=z)
        self._patch(_P([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], [1, 2, 2, 2, 79]), fc=t["mid"], ec=t["line"], lw=lw, z=z + 0.1)
        n = Node(x, y - b, w + a, h + b, label or "volume", "box"); self.nodes.append(n)
        if label: self.text(x + w / 2, y + h / 2, label, size, t.get("on", INK), box=n)
        return n

    def op(self, x, y, s="+", r=4.6, tone="white", size=None, z=4):
        """Circle operator centred at (x, y): '+', 'x', 'c' (concatenate), or any short math."""
        t = self._t(tone); n = Node(x - r, y - r, 2 * r, 2 * r, f"op {s}", "op"); self.nodes.append(n)
        self._patch(_P.circle((x, y), r), fc=t["fill"], ec=t["line"], lw=0.7, z=z); k = r * 0.5
        if s in ("+", "x"):
            q = [((-k, 0), (k, 0)), ((0, -k), (0, k))] if s == "+" else [((-k * .8, -k * .8), (k * .8, k * .8)), ((-k * .8, k * .8), (k * .8, -k * .8))]
            for p0, p1 in q: self._patch(_P([(x + p0[0], y + p0[1]), (x + p1[0], y + p1[1])]), ec=INK, lw=0.8, z=z + 1)
        else: self.text(x, y, s, size or self.base, z=z + 1, box=n)
        return n

    def dot(self, x, y, r=1.4, color=INK, z=5, ec="none", lw=0.5):
        return self._patch(_P.circle((x, y), r), fc=color, ec=ec, lw=lw, z=z)

    def badge(self, x, y, s, tone="gray", r=4.6, z=7, size=None, solid=True):
        """Numbered step marker centred at (x, y)."""
        t = self._t(tone); self._patch(_P.circle((x, y), r), fc=(t["ink"] if tone in ("gray", "white") else t["line"]) if solid else t["fill"], ec="none" if solid else t["line"], lw=0.7, z=z)
        n = Node(x - r, y - r, 2 * r, 2 * r, f"badge {s}", "badge")
        self.text(x, y, str(s), size or self.base - 0.5, "#FFFFFF" if solid else t["ink"], weight="bold", z=z + 1, box=n)
        return n

    def icon(self, name, x, y, size=12.0, color=INK, lw=None, z=5, fill=None):
        """Line icon in a size x size square with its top-left corner at (x, y). icons() lists the names."""
        d = icons()[name]; k = size / 24.0; v, c = [], []
        m = {"M": _P.MOVETO, "L": _P.LINETO, "C": _P.CURVE4}
        for s in d:
            if s[0] == "Z": v.append((x, y)); c.append(_P.CLOSEPOLY); continue
            q = s[1:]
            for i in range(0, len(q), 2): v.append((x + q[i] * k, y + q[i + 1] * k)); c.append(m[s[0]])
        self._patch(_P(v, c), fc=fill or "none", ec=color, lw=lw or max(0.6, size / 17.0), z=z)
        n = Node(x, y, size, size, f"icon {name}", "icon"); self.marks.append(n); return n

    def image(self, img, x, y, w=None, h=None, r=2.0, border="#7B8592", lw=0.6, z=3, crop=True, name="image", backdrop=False):
        """Photo or render, clipped to rounded corners. Give w, h or both; crop=True fills the box without distortion.
        backdrop=True: labels will lie on it (a scene that fills the panel), so the checker lets them."""
        A = plt.imread(img) if isinstance(img, (str, os.PathLike)) else np.asarray(img)
        ih, iw = A.shape[:2]
        if w is None: w = h * iw / ih
        if h is None: h = w * ih / iw
        if crop:
            ar = w / h
            if iw / ih > ar: k = int(round(ih * ar)); o = (iw - k) // 2; A = A[:, o:o + k]
            else: k = int(round(iw / ar)); o = (ih - k) // 2; A = A[o:o + k]
        clip = self._patch(_rrect(x, y, w, h, r), ec="none", z=z)
        im = self.ax.imshow(A, extent=(x, x + w, y + h, y), zorder=z, interpolation="lanczos", aspect="auto"); im.set_clip_path(clip); self.prims.append(dict(kind="image", img=A, x=x, y=y, w=w, h=h, r=r, z=z))
        self.ax.set_xlim(0, self.W); self.ax.set_ylim(self.H, 0)
        if border: self._patch(_rrect(x, y, w, h, r), ec=border, lw=lw, z=z + 0.2)
        dpi = A.shape[1] / (w / 72)
        if dpi < 200: self.notes.append(f"{name}: only {dpi:.0f} dpi at this size (want 300)")
        n = Node(x, y, w, h, name, "backdrop" if backdrop else "box"); self.nodes.append(n)
        return n

    def plot(self, x, y, w, h, frame=None):
        """Real matplotlib axes whose DATA AREA is the rectangle given in points."""
        frame = frame or self.L["frame"]; a = self.fig.add_axes([x / self.W, 1 - (y + h) / self.H, w / self.W, h / self.H], zorder=4); a.patch.set_alpha(0)
        for s in ("top", "right"): a.spines[s].set_visible(frame == "boxed")
        if frame == "none":
            for s in a.spines.values(): s.set_visible(False)
            a.set_xticks([]); a.set_yticks([])
        self.axes.append(a); a._tc_node = Node(x, y, w, h, "plot", "axes"); self.prims.append(dict(kind="axes", ax=a, z=4))
        return a

    def fit(self, a, x, y, w, h):
        """Move and shrink embedded axes until tick labels and axis names lie inside the rectangle and the top of the DATA AREA is at y.
        Titles set with tag() go above y, so panels fitted to one y line up. Call it after labelling."""
        for _ in range(4):
            self.fig.canvas.draw(); b = a.get_tightbbox(self.fig.canvas.get_renderer()).transformed(self.ax.transData.inverted()); p = a.get_position()
            l, r_, t, bt = x - min(b.x0, b.x1), max(b.x0, b.x1) - (x + w), y - (1 - p.y1) * self.H, max(b.y0, b.y1) - (y + h)
            if max(abs(l), abs(r_), abs(t), abs(bt)) < 0.15: break
            a.set_position([p.x0 + l / self.W, p.y0 + bt / self.H, p.width - (l + r_) / self.W, p.height - (t + bt) / self.H])
        return a

    def tag(self, letter, title, x, top, size=None):
        """Panel letter and title, set exactly as tag() sets them above axes whose top edge is at y = top."""
        size = size or self.base + 0.5; self.text(x, top - 5.5, f"({letter})", size, ha="left", va="bottom", weight="bold", role="tag")
        if title: self.text(x + size * 1.75, top - 5.5, title, size, ha="left", va="bottom", role="tag")

    # ---- connectors
    def _head(self, x, y, d, color, z, L=4.2, W=3.5):
        if self.L["head"] == "latex": L, W, notch = L * 1.08, W * 0.84, 1.0
        else: notch = 0.76
        ux, uy = {"r": (1, 0), "l": (-1, 0), "b": (0, 1), "t": (0, -1)}[d] if isinstance(d, str) else d
        px, py = -uy, ux; bx, by = x - ux * L, y - uy * L; nx, ny = x - ux * L * notch, y - uy * L * notch
        self._patch(_P([(x, y), (bx + px * W / 2, by + py * W / 2), (nx, ny), (bx - px * W / 2, by - py * W / 2), (x, y)], [1, 2, 2, 2, 79]), fc=color, z=z, ec="none")
        self.heads.append(((x, y), (bx, by), W))

    def link(self, a, b, label=None, route="auto", mid=0.5, via=None, style="solid", color=INK, lw=0.8, head="end", r=2.6,
             label_pos=0.5, label_side="auto", label_size=None, label_color=None, label_weight="normal", label_at=None, z=2.5):
        """Right-angle connector from a to b (Nodes or Ports). Heads touch the edge.

        route: 'auto', 'hvh', 'vhv', 'hv', 'vh'. mid: where the jog sits, 0..1. via: explicit corner points.
        style: 'solid', 'dashed' or 'dotted'. head: 'end', 'both', 'start' or 'none'. A heavier lw brings a larger head.
        label_side: above a horizontal line and right of a vertical one unless you say 'below' or 'left'.
        label_at: where along the line the label is centred, in points (x on a horizontal line, y on a vertical one), so that labels of neighbouring arrows line up.
        """
        pa, pb = self._ports(a, b); k = max(0.0, lw - 0.8); HL, HW = 4.2 + 1.8 * k, 3.5 + 1.9 * k
        p0, p1 = (pa.x, pa.y), (pb.x, pb.y)
        if via: pts = [p0] + [tuple(v) for v in via] + [p1]
        else:
            ho, hi = pa.side in "lr", pb.side in "lr"
            if route == "auto": route = "hvh" if ho and hi else "vhv" if not ho and not hi else "hv" if ho else "vh"
            if route == "hvh":
                if abs(p0[1] - p1[1]) < 0.05: pts = [p0, p1]
                else: xm = p0[0] + (p1[0] - p0[0]) * mid; pts = [p0, (xm, p0[1]), (xm, p1[1]), p1]
            elif route == "vhv":
                if abs(p0[0] - p1[0]) < 0.05: pts = [p0, p1]
                else: ym = p0[1] + (p1[1] - p0[1]) * mid; pts = [p0, (p0[0], ym), (p1[0], ym), p1]
            elif route == "hv": pts = [p0, (p1[0], p0[1]), p1]
            elif route == "vh": pts = [p0, (p0[0], p1[1]), p1]
            else: raise ValueError(route)
        clean = [pts[0]]
        for q in pts[1:]:
            if math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 0.05: clean.append(q)
        pts = clean
        if len(pts) < 2: self.notes.append(f"link {_nm(a)} -> {_nm(b)} has no length"); return None
        ends = {}
        for which, (tip, prev) in dict(end=(pts[-1], pts[-2]), start=(pts[0], pts[1])).items():
            L = math.hypot(tip[0] - prev[0], tip[1] - prev[1]); ends[which] = ((tip[0] - prev[0]) / L, (tip[1] - prev[1]) / L, L)
        body = [tuple(p) for p in pts]; back = HL * (0.76 if self.L["head"] == "stealth" else 1.0)
        if head in ("end", "both"): u = ends["end"]; body[-1] = (pts[-1][0] - u[0] * back, pts[-1][1] - u[1] * back)
        if head in ("start", "both"): u = ends["start"]; body[0] = (pts[0][0] - u[0] * back, pts[0][1] - u[1] * back)
        ls = {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (0.1, 1.9))}[style]; self._mute, self._parts = True, []
        self._patch(_round_poly(body, r), ec=color, lw=lw, z=z, ls=ls, cap="butt" if style != "dotted" else "round")
        if head in ("end", "both"): self._head(*pts[-1], ends["end"][:2], color, z + 0.1, HL, HW)
        if head in ("start", "both"): self._head(*pts[0], ends["start"][:2], color, z + 0.1, HL, HW)
        self._mute = False; self.prims.append(dict(kind="link", pts=pts, a=pa.node, b=pb.node, head=head, color=color, lw=lw, style=style, r=r, z=z, arts=self._parts))
        rec = dict(pts=pts, a=pa.node, b=pb.node, name=f"{_nm(a)} -> {_nm(b)}", head=head); self.links.append(rec)
        if not self._combing: self.flows.append(dict(a=pa.node, b=pb.node, head=head, pts=pts, rec=rec))
        if label: rec["label"] = self._link_label(pts, label, label_pos, label_side, label_size, label_color or _label_ink(color), label_weight, lw, label_at)
        return rec

    def _link_label(self, pts, s, pos, side, size, color, weight="normal", lw=0.8, at=None):
        seg = [(math.hypot(q[0] - p[0], q[1] - p[1]), p, q) for p, q in zip(pts, pts[1:])]
        _, p, q = max(seg, key=lambda k: k[0]); size = size or self.base - 0.5
        x, y = p[0] + (q[0] - p[0]) * pos, p[1] + (q[1] - p[1]) * pos
        if at is not None: x, y = (at, y) if abs(p[1] - q[1]) < 0.05 else (x, at)
        w, h = self.measure(s, size, weight); off = 2.4 + 2.2 * max(0.0, lw - 0.8)
        if abs(p[1] - q[1]) < 0.05:
            rec = self.text(x, y + (h / 2 + off if side in ("below", "b") else -h / 2 - off), s, size, color, weight=weight, role="linklabel")
            low = 1.3 - (y - lw / 2 - self._bbox(rec).y1)                      # a letter that hangs below the line of writing must not touch the arrow
            if side not in ("below", "b") and 0 < low < 4:
                for t in rec["ts"]: t.set_y(t.get_position()[1] - low)
                self.prims[-1]["y"] -= low
            return rec
        left = side in ("left", "l")
        return self.text(x + (-off - w / 2 if left else off + w / 2), y, s, size, color, weight=weight, role="linklabel")

    def _ports(self, a, b):
        if isinstance(a, Port) and isinstance(b, Port): return a, b
        A = a.node if isinstance(a, Port) and a.node else a; B = b.node if isinstance(b, Port) and b.node else b
        ax0, ax1, ay0, ay1 = (A.x, A.x1, A.y, A.y1) if isinstance(A, Node) else (A.x, A.x, A.y, A.y)
        bx0, bx1, by0, by1 = (B.x, B.x1, B.y, B.y1) if isinstance(B, Node) else (B.x, B.x, B.y, B.y)
        gx, gy = max(bx0 - ax1, ax0 - bx1), max(by0 - ay1, ay0 - by1)
        if gx >= gy: sa, sb = ("r", "l") if bx0 >= ax1 - 0.01 else ("l", "r")
        else: sa, sb = ("b", "t") if by0 >= ay1 - 0.01 else ("t", "b")
        return a if isinstance(a, Port) else a.port(sa), b if isinstance(b, Port) else b.port(sb)

    def _side(self, many, one):
        """The edges a trunk uses: all of the many leave (or are entered) on one and the same side, the one that faces the other end."""
        U = union([m.node if isinstance(m, Port) and m.node else m for m in many]) if all(isinstance(m, (Node, Port)) for m in many) else many[0]
        pu, po = self._ports(U, one); return [m if isinstance(m, Port) else m.port(pu.side) for m in many], po

    def merge(self, sources, target, trunk=None, labels=None, **kw):
        """Several sources joining one trunk that enters the MIDDLE of the target's edge. One arrowhead.
        trunk: where the trunk runs (x for side entries, y for entries from above or below). labels: one short text per source, beside its own branch."""
        tips, hub = self._side(sources, target)
        return self._comb(hub, tips, trunk, labels, True, "merge -> " + _nm(target), kw)

    def fan(self, source, targets, trunk=None, labels=None, **kw):
        """One source feeding several targets: leaves the MIDDLE of its edge, splits on a trunk, enters each target's middle. trunk, labels: as in merge(). head="none" for a tree."""
        tips, hub = self._side(targets, source)
        return self._comb(hub, tips, trunk, labels, False, _nm(source) + " -> ", kw)

    def _comb(self, hub, tips, trunk, labels, inward, name, kw):
        """A trunk with one end on the hub and one on each tip. Every stretch is a single stroke, so corners close and dashes never double up."""
        kw = dict(kw); lab = kw.pop("label", None); hd = kw.pop("head", "end") != "none"; hor = hub.side in "lr"; r = kw.get("r", 2.6); eps = 0.05; recs = []; self._combing = True
        A = lambda p: p.x if hor else p.y                                     # position along the stem
        C = lambda p: p.y if hor else p.x                                     # position along the trunk
        at = lambda a, c: (a, c) if hor else (c, a)
        sg = 1 if hub.side in "rb" else -1; h = C(hub)
        if trunk is not None: t = trunk
        elif tips[0].side == hub.side: t = sg * (max(sg * A(p) for p in [*tips, hub]) + 10)      # a return: the trunk runs outside both
        else: t = (min((A(p) for p in tips), key=lambda v: sg * v) + A(hub)) / 2
        J = lambda c: Port(*at(t, c), hub.side)

        def stroke(p, q, via, head):                                          # p: the end at the tip, q: the end at the hub
            head = head if hd else "none"
            rec = self.link(p, q, via=via, head=head, **kw) if inward else self.link(q, p, via=via[::-1] if via else None, head=head, **kw)
            if rec: rec["name"] = name + ("" if inward else getattr(p.node, "name", "") or "branch"); rec["part"] = True; recs.append(rec)

        def branch(p):                                                        # joins the trunk, curving towards the hub where the line is solid
            d = h - C(p); bend = abs(d) > r + 0.6 and kw.get("style", "solid") == "solid"
            stroke(p, J(C(p) + math.copysign(r + 0.6, d)) if bend else J(C(p)), [at(t, C(p))] if bend else None, "none" if inward else "end")

        order = sorted(tips, key=C); lo, hi = order[0], order[-1]; rest, stem = list(order), True
        if C(lo) < h - eps and C(hi) > h + eps:                               # tips on both sides: one stroke from the first to the last
            rec = self.link(lo, hi, via=[at(t, C(lo)), at(t, C(hi))], head="none" if inward or not hd else "both", **kw); rec["name"] = name + "ends of the trunk"; rest = order[1:-1]
        else:
            far = max(order, key=lambda p: abs(C(p) - h)); level = any(abs(C(p) - h) <= eps for p in order)
            if abs(C(far) - h) > eps:                                         # all on one side: one stroke runs round the corner
                rest = [p for p in order if p is not far]; stem = level
                stroke(far, J(h) if level else hub, [at(t, C(far))] + ([] if level else [at(t, h)]), "end" if (not level or not inward) else "none")
        if stem:
            rec = self.link(J(h), hub, head="end" if hd else "none", **kw) if inward else self.link(hub, J(h), head="none", **kw)
            if rec: rec["name"] = name + "stem"; recs.append(rec)
        for p in rest: branch(p)
        self._combing = False
        if hd:
            for p in tips:
                q = [(p.x, p.y), at(t, C(p)), at(t, h), (hub.x, hub.y)]; self.flows.append(dict(a=p.node, b=hub.node, head="end", pts=q) if inward else dict(a=hub.node, b=p.node, head="end", pts=q[::-1]))
        size, col, side, w = kw.get("label_size"), kw.get("label_color") or _label_ink(kw.get("color", INK)), kw.get("label_side", "auto"), kw.get("label_weight", "normal")
        if lab: self._link_label([at(t, h), (hub.x, hub.y)], lab, 0.5, side, size, col, w, kw.get("lw", 0.8))
        for p, z in zip(tips, labels or []):
            if z: self._link_label([(p.x, p.y), at(t, C(p))], z, 0.5, side, size, col, w, kw.get("lw", 0.8))
        return recs[-1] if recs else None

    def leader(self, x, y, tx, ty, s, size=None, color=INK, ha="left", dot=True, lw=0.6, z=8):
        """Call-out: a dot on the object, an elbow leader, then text beside its end. (x, y) is on the object."""
        pts = [(x, y), (x, ty), (tx, ty)] if abs(y - ty) > 0.05 else [(x, y), (tx, ty)]
        self._patch(_round_poly(pts, 0), ec=color, lw=lw, z=z, cap="butt")
        if dot: self.dot(x, y, 1.2, color, z=z + 0.1)
        return self.text(tx + (2.5 if ha == "left" else -2.5), ty, s, size, color, ha=ha, z=z + 0.2, role="callout")

    def _reg(self, name, *pts):
        self.segs += [(tuple(a), tuple(b), name) for a, b in zip(pts, pts[1:])]

    def line(self, pts, color=INK, lw=0.7, style="solid", z=2, r=0, check=True):
        if check: self._reg("line", *pts)
        ls = {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (0.1, 1.9))}[style]
        return self._patch(_round_poly(list(pts), r), ec=color, lw=lw, z=z, ls=ls, cap="round" if style == "dotted" else "butt")

    def key(self, items, x, y, size=None, gap=11.0, swatch=9.0, at=None):
        """One-line key in the colours of this look. items: (kind, label[, tone[, mark]]) with kind 'solid', 'dashed', 'dotted' or 'box'.
        mark: 'check' or 'x' inside a box, as tokens() draws it. at: one x per entry, to stand each under what it explains."""
        size = size or self.base - 0.5; cx = x; kinds = {}; big = any(len(it) > 3 and it[3] for it in items)
        for i, it in enumerate(items):
            kind, lab = it[0], it[1]; tone = it[2] if len(it) > 2 else None; mk = it[3] if len(it) > 3 else None; cx = at[i] if at else cx
            if kind == "box":
                t = self._t(tone or "gray"); fc = t["fill"] if tone == "white" else t["mid"]; sw, h = (9.0, 8.0) if big else (7.2, 5.6); kinds[lab] = (fc, mk)
                self._patch(_rrect(cx, y - h / 2, sw, h, min(1.2, self.L["r"])), fc=fc, ec=t["line"], lw=0.6, z=5)
                if mk: self.icon(mk, cx + sw / 2 - 3.6, y - 3.6, 7.2, color=t["ink"], lw=0.9, z=5.2)
            else:
                c = self._t(tone)["line"] if tone else INK; sw = swatch + 4
                self.line([(cx, y), (cx + sw - 3.2, y)], c, 0.8, kind, z=5); self._head(cx + sw, y, "r", c, 5.1)
            self.text(cx + sw + 3, y, lab, size, ha="left"); cx += sw + 3 + self.measure(lab, size)[0] + gap
        self.kinds.append(kinds); return cx - gap

    # ---- text with marked spans (prompts, model outputs)
    def rich(self, x, y, parts, size=None, z=6, mono=False, box=None, ha="left"):
        """One line of text in pieces. parts: strings or (string, dict(color, weight, style, size, bg, under)). (x, y) is the left end (ha: or the 'center', or the 'right' end), optical centre of the capitals."""
        size = size or self.base; ts, tint, last = [], [], None; sp = self.measure("a b", size, mono=mono)[0] - self.measure("ab", size, mono=mono)[0]
        if ha != "left":
            wide = 0
            for q in parts: s_, o = (q, {}) if isinstance(q, str) else q; core = s_.strip(" "); wide += (len(s_) - len(core)) * sp + (self.measure(core, o.get("size", size), o.get("weight", "normal"), mono=mono)[0] if core else 0)
            x -= wide * dict(center=0.5, right=1.0)[ha]
        cx = x
        for q in parts:
            s_, o = (q, {}) if isinstance(q, str) else q
            core = _tidy(s_.strip(" ")); fs = o.get("size", size); lead, tail = len(s_) - len(s_.lstrip(" ")), len(s_) - len(s_.rstrip(" ")) if core else 0; cx += lead * sp
            if core:
                w = self.measure(core, fs, o.get("weight", "normal"), mono=mono)[0]
                if o.get("bg"):
                    e = min(1.4, max(0.0, (cx - last) / 2 - 0.2)) if last is not None else 1.4      # half the blank, less a hairline, where the word before is tinted too
                    tint.append([cx - e, cx + w + 1.4, (self._t if self.look == "mono" else _tone)(o["bg"])["mid"] if o["bg"] in TONES else o["bg"]])
                    if e < 1.4: tint[-2][1] = last + e
                last = cx + w if o.get("bg") else None
                if o.get("under"): self.line([(cx, y + size * 0.55), (cx + w, y + size * 0.55)], _tone(o["under"])["line"] if o["under"] in TONES else o["under"], 0.8, z=z, check=False)
                ts.append(self.ax.text(cx, y + 0.358 * size + _lift(core, fs), core, fontsize=fs, color=o.get("color", INK), fontweight=o.get("weight", "normal"), fontstyle=o.get("style", "normal"), ha="left", va="baseline", zorder=z, **(dict(fontfamily=self.mono) if mono else {}))); cx += w
            cx += tail * sp
        for a, b, c in tint: self._patch(_rrect(a, y - size * 0.68, b - a, size * 1.36, 1.5), fc=c, z=z - 0.5)
        self.texts.append(dict(ts=ts, s="".join(q if isinstance(q, str) else q[0] for q in parts), size=size, box=box, role="rich", color=INK))
        return cx

    def wrap(self, s, width, size=None, weight="normal", mono=False):
        """Break a sentence into lines no wider than width points."""
        out = []
        for para in s.split("\n"):
            cur = ""; pre = para[: len(para) - len(para.lstrip(" "))]                # code keeps its indent
            for w in para.lstrip(" ").split(" "):
                t = cur + " " + w if cur else w
                if cur and self.measure(pre + t, size, weight, mono=mono)[0] > width: out.append(pre + cur); cur = w
                else: cur = t
            out.append(pre + cur)
        return "\n".join(out)

    # ---- physical drawings: vectors, dimensions, contact elements (diagonals are fine here)
    def vec(self, x0, y0, x1, y1, label=None, color=INK, lw=1.0, size=None, at=0.55, side="auto", off=None, z=6, both=False):
        """Physical vector (force, velocity, displacement) from (x0, y0) to its tip. The label sits beside the shaft, at the fraction `at`;
        side: 'auto' (above, or right of a vertical arrow), or 'other'. off: exact offset in points instead."""
        L = math.hypot(x1 - x0, y1 - y0); u = ((x1 - x0) / L, (y1 - y0) / L); self._reg("vector", (x0, y0), (x1, y1))
        self._patch(_P([(x0 + (u[0] * 3 if both else 0), y0 + (u[1] * 3 if both else 0)), (x1 - u[0] * 3, y1 - u[1] * 3)]), ec=color, lw=lw, z=z, cap="butt")
        self._head(x1, y1, u, color, z + 0.1, 4.6, 3.8)
        if both: self._head(x0, y0, (-u[0], -u[1]), color, z + 0.1, 4.6, 3.8)
        if label:
            size = size or self.base; w, h = self.measure(label, size); n = (u[1], -u[0])
            if n[1] > 0.05 or (abs(n[1]) <= 0.05 and n[0] < 0): n = (-n[0], -n[1])
            if side == "other": n = (-n[0], -n[1])
            d = 3.0 + abs(n[0]) * w / 2 + abs(n[1]) * h / 2; mx, my = x0 + (x1 - x0) * at, y0 + (y1 - y0) * at
            self.text(mx + (off[0] if off else n[0] * d), my + (off[1] if off else n[1] * d), label, size, _label_ink(color), z=z + 0.2)

    def dim(self, x0, y0, x1, y1, label, color=MUTED, size=None, off=5.0, ticks=True):
        """Dimension line with two heads and a centred label."""
        self.vec(x0, y0, x1, y1, color=color, lw=0.6, both=True); hor = abs(y1 - y0) < abs(x1 - x0)
        if ticks:
            for a, b in ((x0, y0), (x1, y1)): self.line([(a, b - 3), (a, b + 3)] if hor else [(a - 3, b), (a + 3, b)], color, 0.6)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return self.text(mx, my - off, label, size or self.base - 0.5, color) if hor else self.text(mx + off, my, label, size or self.base - 0.5, color, ha="left")

    def turn(self, cx, cy, r, a0, a1, color=MUTED, lw=0.8, label=None, z=6, size=None):
        """Arc with a head from angle a0 to a1 in degrees, counter-clockwise positive: joint angles, rotations."""
        th = np.radians(np.linspace(a0, a1, 40)); X, Y = cx + r * np.cos(th), cy - r * np.sin(th); k = max(2, int(3.0 / max(1e-6, abs(math.radians(a1 - a0)) * r) * 40))
        self._patch(_P(np.column_stack([X[:-k], Y[:-k]])), ec=color, lw=lw, z=z, cap="butt"); d = np.array([X[-1] - X[-k - 1], Y[-1] - Y[-k - 1]]); d /= np.hypot(*d)
        self._head(X[-1], Y[-1], tuple(d), color, z + 0.1, 3.6, 3.0)
        if label: m = math.radians((a0 + a1) / 2); self.text(cx + (r + 5.5) * math.cos(m), cy - (r + 5.5) * math.sin(m), label, size, color)

    def spring(self, x0, y0, x1, y1, n=5, amp=3.0, color=INK, lw=0.8, z=4):
        """Zig-zag spring between two points."""
        a, b = np.array([x0, y0], float), np.array([x1, y1], float); L = np.hypot(*(b - a)); u = (b - a) / L; v = np.array([-u[1], u[0]]); e = L * 0.14
        t = np.linspace(e, L - e, 2 * n + 2); p = [a, a + u * e] + [a + u * q + v * amp * (1 if i % 2 else -1) for i, q in enumerate(t[1:-1])] + [b - u * e, b]
        self._patch(_P([tuple(q) for q in p]), ec=color, lw=lw, z=z); self._reg("spring", (x0, y0), (x1, y1))

    def damper(self, x0, y0, x1, y1, w=6.0, color=INK, lw=0.8, z=4):
        """Dashpot between two points."""
        a, b = np.array([x0, y0], float), np.array([x1, y1], float); L = np.hypot(*(b - a)); u = (b - a) / L; v = np.array([-u[1], u[0]]) * w / 2
        self._reg("damper", (x0, y0), (x1, y1))
        c0, c1, pi = a + u * L * 0.36, a + u * L * 0.64, a + u * L * 0.52
        for q in ([a, c0], [c1 + v, c0 + v, c0 - v, c1 - v], [pi + v * 0.8, pi - v * 0.8], [pi, b]): self._patch(_P([tuple(k) for k in q]), ec=color, lw=lw, z=z)

    def ground(self, x0, y0, x1, y1, side=1, step=4.0, depth=3.6, color=MUTED, lw=0.6, z=3):
        """Fixed surface: a line with hatching on one side (side = 1 or -1)."""
        a, b = np.array([x0, y0], float), np.array([x1, y1], float); L = np.hypot(*(b - a)); u = (b - a) / L; v = np.array([-u[1], u[0]]) * side
        self._patch(_P([tuple(a), tuple(b)]), ec=INK, lw=0.9, z=z + 0.1, cap="butt")
        for q in np.arange(max(step * 0.5, depth * 0.8), L + 0.01, step): p = a + u * q; r = p + v * depth - u * depth * 0.8; self._patch(_P([tuple(p), tuple(r)]), ec=color, lw=lw, z=z)

    # ---- robotics
    def frame_axes(self, x, y, L=11.0, theta=0.0, labels=("x", "y"), size=None, lw=1.0, z=6):
        """Planar coordinate frame: x red, y green. theta in degrees, counter-clockwise."""
        for k, (c, a) in enumerate((("#C8453C", theta), ("#3A8E58", theta + 90))):
            u = (math.cos(math.radians(a)), -math.sin(math.radians(a)))
            tip = (x + u[0] * L, y + u[1] * L); self._patch(_P([(x, y), (tip[0] - u[0] * 3, tip[1] - u[1] * 3)]), ec=c, lw=lw, z=z, cap="butt"); self._head(*tip, u, c, z, 3.8, 3.2)
            if labels: self.text(tip[0] + u[0] * 4.2, tip[1] + u[1] * 4.2, f"${labels[k]}$", size or self.base - 0.5, _label_ink(c), z=z)
        self.dot(x, y, 1.2, INK, z=z + 0.1)

    def arm(self, x, y, links=(26, 22, 12), angles=(70, -50, -60), width=5.0, tone="gray", accent="orange", grip=5.0, z=4, base=True, ghost=False):
        """Side view of an articulated arm standing at (x, y). angles are relative, in degrees. Returns joint points, tool point last."""
        t, ac = _tone(tone), _tone(accent); a = 0.0; p = [(x, y)]; al = 0.35 if ghost else None
        for L, q in zip(links, angles):
            a += q; p.append((p[-1][0] + L * math.cos(math.radians(a)), p[-1][1] - L * math.sin(math.radians(a))))
        if base and not ghost:
            self._patch(_rrect(x - width * 1.25, y + width * 0.55, width * 2.5, width * 0.95, 1.0), fc=t["line"], z=z - 0.3)
            self._patch(_P([(x - width * .75, y + width * .6), (x - width * .5, y), (x + width * .5, y), (x + width * .75, y + width * .6), (x - width * .75, y + width * .6)], [1, 2, 2, 2, 79]), fc=t["mid"], ec=t["line"], lw=0.6, z=z - 0.2)
        for i in range(len(links)):
            w = width * (1 - 0.16 * i)
            self.ax.plot(*zip(p[i], p[i + 1]), color=t["line"], lw=w + 1.2, solid_capstyle="round", zorder=z + i * 0.1, alpha=al)
            self.ax.plot(*zip(p[i], p[i + 1]), color=t["fill"], lw=w, solid_capstyle="round", zorder=z + i * 0.1 + 0.05, alpha=al)
        for i, q in enumerate(p[:-1]):
            self._patch(_P.circle(q, width * 0.42 * (1 - 0.12 * i)), fc=ac["mid"], ec=ac["line"], lw=0.7, z=z + 1, alpha=al)
        u = (math.cos(math.radians(a)), -math.sin(math.radians(a))); n = (-u[1], u[0]); e = p[-1]
        if grip:
            g = grip * 0.55
            for s in (-1, 1):
                q = [(e[0] + n[0] * s * g * .2, e[1] + n[1] * s * g * .2), (e[0] + n[0] * s * g, e[1] + n[1] * s * g), (e[0] + n[0] * s * g + u[0] * grip, e[1] + n[1] * s * g + u[1] * grip)]
                self._patch(_round_poly(q, 0.6), ec=t["line"], lw=1.3, z=z + 0.9, alpha=al)
        p.append((e[0] + u[0] * grip, e[1] + u[1] * grip))
        return p

    def arm_to(self, x, y, tx, ty, links=(34, 28, 10), tool=0.0, elbow=1, **kw):
        """Like arm(), but places the end of the last link at (tx, ty) with the tool pointing at angle `tool` (degrees). elbow: 1 up, -1 down."""
        a = math.radians(tool); wx, wy = tx - links[2] * math.cos(a) - x, y - (ty + links[2] * math.sin(a)); r = math.hypot(wx, wy); L1, L2 = links[0], links[1]
        if not abs(L1 - L2) <= r <= L1 + L2: raise ValueError(f"out of reach: wrist is {r:.0f} pt away, the first two links span {abs(L1 - L2):.0f} to {L1 + L2:.0f}")
        q1 = math.atan2(wy, wx) + elbow * math.acos((L1 ** 2 + r ** 2 - L2 ** 2) / (2 * L1 * r)); q2 = elbow * (math.acos((L1 ** 2 + L2 ** 2 - r ** 2) / (2 * L1 * L2)) - math.pi)
        d = math.degrees; return self.arm(x, y, links=links, angles=(d(q1), d(q2), tool - d(q1) - d(q2)), **kw)

    def filmstrip(self, images, x, y, w, gap=2.0, ratio=4 / 3, times=None, arrow=True, r=1.5, size=None):
        """Equal frames from left to right with a time axis below."""
        slots = split(x, x + w, len(images), gap); h = slots[0][1] / ratio; out = []
        for i, (im, (px, pw)) in enumerate(zip(images, slots)): out.append(self.image(im, px, y, pw, h, r=r, name=f"frame {i + 1}"))
        yb = y + h + 4.5
        if arrow: self.line([(x, yb), (x + w - 3.2, yb)], MUTED, 0.8); self._head(x + w, yb, "r", MUTED, 3)
        if times:
            for (px, pw), s in zip(slots, times): self.text(px + pw / 2, yb + 6.0, s, size or self.base - 0.5, MUTED)
        return out

    # ---- finish
    def export(self, path, scale=None):
        """An editable copy: .svg (live text, named groups), .pptx (native shapes, connectors that stay attached) or .drawio. scale: size relative to print."""
        from topconf_export import export
        return export(self, path, scale)

    def save(self, path, check=True, preview=None, proof=None, also=(), **kw):
        """Save at exact size, then print the checks. preview: also write a 300 dpi PNG. also: editable copies, e.g. ["fig.pptx", "fig.drawio", "fig.svg"].
        proof: also write ONE picture to judge from: the page enlarged, then at printed size in colour and in grey."""
        self.fig.savefig(path, bbox_inches=None, pad_inches=0, facecolor=self.fig.get_facecolor(), **kw)
        if preview: _preview(self.fig, path, preview)
        if proof: _proof(self.fig, path, proof)
        for q in [also] if isinstance(also, (str, os.PathLike)) else also:
            try: self.export(q)
            except SystemExit as e: print(f"  not exported: {e}")
        if check:
            from topconf_check import check_canvas
            return check_canvas(self, path)


def _preview(fig, path, png, dpi=300):
    """Rasterise the saved PDF, so that the preview shows what is printed; fall back to matplotlib's own PNG."""
    if str(path).lower().endswith(".pdf"):
        try:
            import pymupdf
            pymupdf.open(str(path))[0].get_pixmap(dpi=dpi).save(str(png)); return
        except Exception: pass
        if shutil.which("pdftoppm"):
            if subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", str(path), str(pathlib.Path(png).with_suffix(""))], capture_output=True).returncode == 0: return
    fig.savefig(png, dpi=dpi, bbox_inches=None, pad_inches=0, facecolor=fig.get_facecolor())


def _proof(fig, path, out):
    """One look per round: 300 dpi above, printed size (about 110 dpi on a laptop) in colour and grey below."""
    from PIL import Image
    big = pathlib.Path(out); _preview(fig, path, big); a = Image.open(big).convert("RGB")
    w = round(fig.get_figwidth() * 110); s = a.resize((w, round(a.height * w / a.width)), Image.LANCZOS); g = s.convert("L").convert("RGB")
    side = 2 * w + 60 <= a.width; H = s.height + 40 if side else 2 * s.height + 60
    page = Image.new("RGB", (max(a.width, w) + 40, a.height + 60 + H), "#C9CDD3"); page.paste(a, (20, 20)); page.paste(s, (20, a.height + 50))
    page.paste(g, (w + 60, a.height + 50) if side else (20, a.height + s.height + 70)); page.save(out)


def _owned(fn):
    """Remember which part a primitive belongs to, so that an export can group it."""
    @functools.wraps(fn)
    def g(self, *a, **k):
        i = len(self.prims); n = fn(self, *a, **k)
        if isinstance(n, Node):
            for q in self.prims[i:]: q.setdefault("own", n)
        return n
    return g


def _nm(n):
    n = n.node if isinstance(n, Port) and n.node else n
    return getattr(n, "name", "") or "point"


def icons():
    global _ICONS
    if _ICONS is None:
        _ICONS = json.loads((_HERE.parent / "assets" / "icons.json").read_text(encoding="utf-8"))["icons"]
    return _ICONS


# ---------------------------------------------------------------- results plots
def panels(venue="neurips", width="full", height=110, ncols=1, nrows=1, base=7.0, family=None, grid=False, frame=None, look="soft", **kw):
    """Figure and axes for data panels at final size (height in points), with constrained layout."""
    use(venue, family=family, base=base, grid=grid, frame=frame, look=look)
    return plt.subplots(nrows, ncols, figsize=(width_in(venue, width), height / 72), layout="constrained", **kw)


def styles(names, ours=None):
    """One fixed colour, marker and dash per method. 'ours' gets the accent, a heavier line and the top layer."""
    out, i = {}, 0; look = _NOW["look"]; cyc = _CYCLES[look]; hero = accent(look)
    if look == "mono": cyc = ["#5A5A5A", "#8C8C8C"] * 4
    for n in names:
        if n == ours or (isinstance(ours, (list, tuple)) and n in ours):
            out[n] = dict(color=hero, marker="o", linestyle="-", linewidth=1.7, zorder=5)
        else:
            out[n] = dict(color=cyc[i % len(cyc)], marker=MARKERS[(i + 1) % len(MARKERS)], linestyle=DASHES[i % len(DASHES)], linewidth=1.1, zorder=3); i += 1
    return out


def errband(ax, x, runs, label=None, stat="ci95", alpha=0.18, every=None, **style):
    """Mean line over independent runs (runs x steps) with a band. Returns the words for the caption."""
    R = np.asarray(runs, float); n = R.shape[0]; m = R.mean(0); s = R.std(0, ddof=1) if n > 1 else np.zeros_like(m)
    t95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}
    h = {"sd": s, "sem": s / math.sqrt(n), "ci95": s / math.sqrt(n) * t95.get(n, 1.96 + 2.4 / max(n - 1, 1))}[stat]
    st = dict(style); mk = st.pop("marker", None)
    ax.plot(x, m, label=label, marker=mk if every else None, markevery=every, **st)
    ax.fill_between(x, m - h, m + h, color=st.get("color"), alpha=alpha, linewidth=0, zorder=st.get("zorder", 3) - 0.5)
    return f"mean over n = {n} runs; band: " + {"sd": "standard deviation", "sem": "standard error", "ci95": "95% confidence interval (t)"}[stat]


def tag(ax, letter, title=None, dx=0, size=None):
    """Panel letter (bold) and short title (regular) on one line above the axes, left aligned with the axes edge."""
    size = size or mpl.rcParams["axes.titlesize"]
    ax.annotate(f"({letter})", (0, 1), xytext=(dx, 5.5), xycoords="axes fraction", textcoords="offset points", fontsize=size, fontweight="bold", ha="left", va="baseline")
    if title: ax.annotate(title, (0, 1), xytext=(dx + size * 1.75, 5.5 - _lift(title, size)), xycoords="axes fraction", textcoords="offset points", fontsize=size, ha="left", va="baseline")


def note(ax, s, xy, off=(0, 0), color=INK, ha="left", size=None, coords="data", weight="normal"):
    """One line of text inside a plot. off: points from xy to the optical centre of the text, right and UP (on a Fig canvas y counts down)."""
    size = size or mpl.rcParams["legend.fontsize"]
    return ax.annotate(s, xy, xytext=(off[0], off[1] - 0.358 * size - _lift(s, size)), xycoords=coords, textcoords="offset points", ha=ha, va="baseline",
                       fontsize=size, color=color, fontweight=weight, annotation_clip=False, zorder=7)


def phase(ax, t0, t1, label=None, tone="blue", color=None):
    """Pale vertical band over an interval (contact, hold, a training stage) with its name at the top."""
    t = _tone(tone); ax.axvspan(t0, t1, color=color or t["fill"], lw=0, zorder=0)
    if label: note(ax, label, ((t0 + t1) / 2, 1), (0, -6.5), t["ink"], ha="center", coords=("data", "axes fraction"))


def end_labels(ax, labels, xs, ys, colors, dx=3, size=None, min_gap=None):
    """Name each line at its right end; labels that would collide are pushed apart."""
    size = size or mpl.rcParams["legend.fontsize"]; ax.figure.canvas.draw()
    tr = ax.transData; px = [tr.transform((a, b)) for a, b in zip(xs, ys)]; k = ax.figure.dpi / 72; g = (min_gap or size * 1.12) * k
    order = np.argsort([p[1] for p in px]); pos = np.array([px[i][1] for i in order], float)
    for _ in range(200):
        d = np.diff(pos); bad = np.where(d < g - 1e-6)[0]
        if not len(bad): break
        for i in bad: e = (g - (pos[i + 1] - pos[i])) / 2; pos[i] -= e; pos[i + 1] += e
    for q, i in zip(pos, order):
        note(ax, labels[i], (xs[i], ys[i]), (dx, (q - px[i][1]) / k), colors[i], size=size)


def logticks(ax, axis="x", at=None, fmt="{:g}"):
    """Plain numbers on a log axis at the values given; no minor labels."""
    a = ax.xaxis if axis == "x" else ax.yaxis
    if at is not None: a.set_major_locator(mpl.ticker.FixedLocator(at))
    a.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: (f"{v / 1e6:g}M" if v >= 1e6 else f"{v / 1e3:g}k" if v >= 1e3 else fmt.format(v))))
    a.set_minor_formatter(mpl.ticker.NullFormatter())


def bars(ax, groups, data, err=None, ours=None, width=0.82, colors=None, labels=False, fmt="{:.0f}"):
    """Grouped bars from zero. data: {method: [value per group]}; err: same shape, or None. Say in the caption what err is."""
    names = list(data); st = styles(names, ours); w = width / len(names); x = np.arange(len(groups))
    for i, n in enumerate(names):
        c = (colors or {}).get(n, st[n]["color"]); xs = x + (i - (len(names) - 1) / 2) * w
        ax.bar(xs, data[n], w * 0.92, color=c, label=n, zorder=3, linewidth=0, yerr=None if err is None else err[n],
               error_kw=dict(ecolor="#3A424D", elinewidth=0.7, capsize=1.4, capthick=0.7, zorder=4))
        if labels:
            for a, v in zip(xs, data[n]): ax.annotate(fmt.format(v), (a, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=mpl.rcParams["xtick.labelsize"])
    ax.set_xticks(x, groups); ax.tick_params(axis="x", length=0); ax.set_ylim(bottom=0)
    return st


def shared_legend(fig, ax, ncols=None, loc="outside upper center", **kw):
    """One legend for all panels, above them."""
    h, l = ax.get_legend_handles_labels()
    return fig.legend(h, l, loc=loc, ncols=ncols or len(l), **kw)


def finish(fig, path, venue="neurips", width="full", preview=None, proof=None, min_pt=6.0):
    """Save a results figure at exact size and print the checks. preview: 300 dpi PNG. proof: enlarged, printed size and grey in one picture."""
    fig.savefig(path, bbox_inches=None, pad_inches=0)
    if preview: _preview(fig, path, preview)
    if proof: _proof(fig, path, proof)
    from topconf_check import check_plot
    return check_plot(fig, path, width_in(venue, width), min_pt)


# ---------------------------------------------------------------- more parts: theory, text, maps, statistics
from topconf_parts import *                          # noqa: E402,F401,F403  adds methods to Fig and helpers for axes
from topconf_parts import __all__ as _parts          # noqa: E402
__all__ += _parts
for _m in ("box", "stack", "sheet", "cylinder", "bubble", "card", "chip", "op", "badge", "icon", "image", "tokens", "matrix", "cuboid", "circle", "arm", "bot"):
    if hasattr(Fig, _m): setattr(Fig, _m, _owned(getattr(Fig, _m)))
