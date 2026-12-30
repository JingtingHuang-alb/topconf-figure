"""More parts for topconf: graphs and proofs, dialogue and tokens, maps and robots, and statistics that hold up in review.

Loaded by topconf itself. The first half adds methods to Fig (canvas points, origin at the top left);
the second half works on matplotlib axes (data coordinates). Nothing here invents data: every helper draws or summarises what you pass in.
"""
from __future__ import annotations
import math, re
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.path import Path as _P
from matplotlib.patches import Ellipse, FancyArrowPatch
import topconf as _tc
from topconf import Fig, Node, Port, INK, MUTED, TONES, _rrect, _round_poly, _tone, _label_ink, _lift, note

__all__ = ["iso", "contours", "field", "trail", "cov_ellipse", "ridge", "ecdf", "dots", "heat", "cbar", "zoom", "pareto", "mark", "crossing", "scalebar", "reliability",
           "iqm", "profile", "intervals", "wilson", "boot", "peak", "ink_on"]


def ink_on(c, dark=INK, light="#FFFFFF"):
    """Dark or light text, whichever reads better on colour c."""
    q = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in mpl.colors.to_rgb(c)]; L = 0.2126 * q[0] + 0.7152 * q[1] + 0.0722 * q[2]
    return light if 1.05 / (L + 0.05) > (L + 0.05) / 0.063 else dark


# ================================================================ canvas parts (methods of Fig)
def brace(self, x0, y0, x1, y1, label=None, side="t", depth=5.0, color=MUTED, lw=0.7, size=None, z=5):
    """Curly brace over the span from (x0, y0) to (x1, y1); its tip points to `side`: 't', 'b', 'l' or 'r'. The label sits beyond the tip."""
    hor = side in "tb"; s = -1 if side in "tl" else 1; L = abs(x1 - x0) if hor else abs(y1 - y0); a = min(x0, x1) if hor else min(y0, y1); b = x0 if not hor else y0
    q = min(depth * 0.9, L / 4); h = depth / 2; m = a + L / 2; at = (lambda u, v: (u, b + s * v)) if hor else (lambda u, v: (b + s * v, u))
    v = [at(a, 0), at(a, h), at(a + q, h), at(m - q, h), at(m, h), at(m, depth), at(m, h), at(m + q, h), at(a + L - q, h), at(a + L, h), at(a + L, 0)]
    self._patch(_P(v, [1, 3, 3, 2, 3, 3, 3, 3, 2, 3, 3]), ec=color, lw=lw, z=z, cap="butt"); self._reg("brace", at(a, 0), at(a + q / 2, h), at(a + L - q / 2, h), at(a + L, 0)); self._reg("brace", at(m, h), at(m, depth))
    if label:
        size = size or self.base - 0.5; w, k = self.measure(label, size); d = depth + 3.0; x, y = at(m, d)
        return self.text(x, y + s * k / 2, label, size, _label_ink(color)) if hor else self.text(x, y, label, size, _label_ink(color), ha="left" if s > 0 else "right")


def circle(self, x, y, r=8.0, label="", tone="white", shade=False, size=None, lw=None, ls="-", name=None, z=3, color=None):
    """Node of a graph centred at (x, y). shade=True is the usual mark for an observed variable. Join circles with edge(), not with link()."""
    t = self._t(tone); n = Node(x - r, y - r, 2 * r, 2 * r, name or label or "node", "node"); n.rad = r; self.nodes.append(n)
    fc = "#DDE1E6" if shade and tone in ("white", "gray") else t["mid"] if shade else t["fill"]
    self._patch(_P.circle((x, y), r), fc=fc, ec=t["line"], lw=lw or self.L["lw"] + 0.1, z=z, ls=ls)
    if label: self.text(x, y, label, size or self.base, color or (INK if shade else t.get("on", INK)), box=n, z=z + 2)
    return n


def _exit(n, p, q, gap):
    """Is point p still inside node n (grown by gap)?"""
    if n.kind in ("node", "op"): return math.hypot(p[0] - n.cx, p[1] - n.cy) < (getattr(n, "rad", n.w / 2) + gap)
    return n.x - gap < p[0] < n.x1 + gap and n.y - gap < p[1] < n.y1 + gap


def edge(self, a, b, label=None, bend=0.0, style="solid", color=INK, lw=0.8, head="end", at=0.5, side=None, size=None, gap=0.4, z=2.6, label_color=None):
    """Edge of a graph, straight or bent, cut at the rims of both nodes. bend: sagitta as a fraction of the length, positive to the left of the direction of travel.
    The label sits outside the bend; side=1 or -1 puts it left or right of the direction of travel. For graphs only (causal diagrams, networks, state machines); boxes of a pipeline are joined with link()."""
    side = side or (1 if bend >= 0 else -1); A, B = np.array([a.cx, a.cy]), np.array([b.cx, b.cy]); d = B - A; L = np.hypot(*d); nrm = np.array([d[1], -d[0]]) / L; C = (A + B) / 2 + nrm * 2 * bend * L
    f = lambda t: (1 - t) ** 2 * A + 2 * t * (1 - t) * C + t * t * B; T = np.linspace(0, 1, 801); Q = np.array([f(t) for t in T])
    i = next(k for k in range(801) if not _exit(a, Q[k], None, gap)); j = next(k for k in range(800, -1, -1) if not _exit(b, Q[k], None, gap)); t0, t1 = T[i], T[j]
    k = max(0.0, lw - 0.8); HL, HW = 4.2 + 1.8 * k, 3.5 + 1.9 * k; back = HL * (0.76 if self.L["head"] == "stealth" else 1.0)
    def inset(t, sgn):
        p = f(t); u = t
        while np.hypot(*(f(u) - p)) < back and 0 < u < 1: u += sgn / 1600
        return u
    e1 = inset(t1, -1) if head in ("end", "both") else t1; e0 = inset(t0, 1) if head in ("start", "both") else t0
    q0, q2 = f(e0), f(e1); q1 = (1 - e0) * (1 - e1) * A + (e0 * (1 - e1) + e1 * (1 - e0)) * C + e0 * e1 * B                       # control point of the cut curve
    ls = {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (0.1, 1.9))}[style]
    self._mute, self._parts = True, []; self._patch(_P([tuple(q0), tuple(q1), tuple(q2)], [1, 3, 3]), ec=color, lw=lw, z=z, ls=ls, cap="butt" if style != "dotted" else "round")
    for w, t, s in (("end", t1, e1), ("start", t0, e0)):
        if head in (w, "both"): u = f(t) - f(s); u /= np.hypot(*u); self._head(*f(t), tuple(u), color, z + 0.1, HL, HW)
    P = [tuple(f(t)) for t in np.linspace(t0, t1, 9)]; self._reg("edge", *P); self._mute = False
    self.prims.append(dict(kind="edge", pts=[tuple(f(t0)), tuple((1 - t0) * (1 - t1) * A + (t0 * (1 - t1) + t1 * (1 - t0)) * C + t0 * t1 * B), tuple(f(t1))], bend=bend, a=a, b=b, head=head, color=color, lw=lw, style=style, z=z, arts=self._parts))
    self.flows.append(dict(a=a, b=b, head=head, pts=P))
    if label:
        p = f(t0 + (t1 - t0) * at); size = size or self.base - 0.5; w, h = self.measure(label, size); n2 = nrm * (1 if side > 0 else -1); o = 2.6 + abs(n2[0]) * w / 2 + abs(n2[1]) * h / 2
        self.text(p[0] + n2[0] * o, p[1] + n2[1] * o, label, size, label_color or _label_ink(color), role="linklabel")
    return dict(a=a, b=b)


def plate(self, items, label="", pad=(7, 6, 7, 6), size=None, color="#1A1A1A", lw=0.6, r=2.0):
    """Plate of a graphical model: a frame around repeated nodes, with the count at the lower right inside it."""
    size = size or self.base - 0.5; p = list(pad); p[3] += size + 1.0 if label else 0; g = _tc.union(items, tuple(p)); g.name = f"plate {label}"
    self._patch(_rrect(g.x, g.y, g.w, g.h, r), ec=color, lw=lw, z=1.5); self.groups.append(g)
    if label: self.text(g.x1 - 4, g.y1 - 3.4 - 0.36 * size, label, size, ha="right", role="title")
    return g


def turns(self, x, y, w, rows, who_w=44.0, gap=3.6, size=None, pad=(5.0, 4.4), lead=1.34, r=None):
    """A dialogue or a tool-call trace, one card per turn, height fitted to the text.
    rows: dicts with who, text and optionally tone, mono (code or tool output), marks and under ({substring or compiled pattern: tone}, a tint behind or a line below every match), sub (a muted line under who), cut (muted note at the right end, e.g. '112 more lines').
    Returns the Nodes of the cards, in order."""
    self._talk = True
    size = size or self.base - 0.5; out = []; cy = y; r = self.L["r"] if r is None else r
    for q in rows:
        t = self._t(q.get("tone", "white")); mono = q.get("mono", False); sz = size - 0.25 if mono else size
        lines = self.wrap(q["text"], w - who_w - 2 * pad[0], sz, mono=mono).split("\n"); h = 2 * pad[1] + 0.72 * sz + (len(lines) - 1) * lead * sz
        n = Node(x + who_w, cy, w - who_w, h, q["who"], "box"); self.nodes.append(n)
        self._patch(_rrect(n.x, n.y, n.w, n.h, r), fc=q.get("fill") or (t["fill"] if self.look != "flat" else _tone(q.get("tone", "white"))["fill"]), ec=t["line"] if q.get("tone", "white") != "white" or self.look in ("tex", "mono") else "#C4CAD2", lw=0.6, z=3)
        self.text(x + who_w - 5, cy + pad[1] + 0.36 * size, q["who"], size, _tone(q.get("tone", "white"))["ink"] if self.look != "mono" else "#000000", ha="right", weight="bold", role="caps")
        if q.get("sub"): self.text(x + who_w - 5, cy + pad[1] + 0.36 * size + 1.17 * size, q["sub"], max(6.0, size - 0.5), MUTED, ha="right", role="caps")
        spans = [(k, dict(bg=v)) for k, v in q.get("marks", {}).items()] + [(k, dict(under=v)) for k, v in q.get("under", {}).items()]
        for i, ln in enumerate(lines):
            parts = [ln]
            for k, o in spans:
                nxt = []; pat = re.compile(re.escape(k)) if isinstance(k, str) else k
                for z in parts:
                    if not isinstance(z, str): nxt.append(z); continue
                    at = 0
                    for g in pat.finditer(z): nxt += [z[at:g.start()], (g.group(), o)]; at = g.end()
                    nxt.append(z[at:])
                parts = [z for z in nxt if z != ""]
            if ln.strip(): self.rich(n.x + pad[0], cy + pad[1] + 0.36 * sz + i * lead * sz, parts, sz, mono=mono, box=n)
        if q.get("cut"): self.text(n.x1 - pad[0], n.y1 - pad[1] - 0.36 * size, q["cut"], max(6.0, size - 0.5), MUTED, ha="right", box=n)
        out.append(n); cy += h + gap
    return out


def strip(self, x, y, w, words, values, cmap=None, vmin=0.0, vmax=None, size=None, lead=1.75, outline=(), top=0.55):
    """Token-level marking: words set as running text, each on a tint for its value (attention, attribution, log-probability).
    outline: indices framed in red. top: how far up the colour map the largest value goes; 0.55 keeps black type readable on every tint. Returns a Node around the text."""
    size = size or self.base; cmap = cmap or ("Greys" if self.look == "mono" else "Blues"); vmax = vmax if vmax is not None else float(np.nanmax(values)); cm = mpl.colormaps[cmap] if isinstance(cmap, str) else cmap; cx, cy = x, y + size * 0.72; ts = []
    for i, (s, v) in enumerate(zip(words, values)):
        k = self.measure(s, size)[0] + 2.6
        if cx + k > x + w + 0.05 and cx > x: cx = x; cy += size * lead
        c = mpl.colors.to_hex(cm(top * np.clip((v - vmin) / (vmax - vmin), 0, 1))); self._patch(_rrect(cx, cy - size * 0.72, k, size * 1.44, 1.0), fc=c, z=4)
        if i in outline: self._patch(_rrect(cx, cy - size * 0.72, k, size * 1.44, 1.0), ec=self.accent, lw=0.8, z=4.6)
        ts.append(self.ax.text(cx + k / 2, cy + 0.358 * size, s, fontsize=size, color=ink_on(c), ha="center", va="baseline", zorder=5)); cx += k + 0.8
    self.texts.append(dict(ts=ts, s=" ".join(words), size=size, box=None, role="strip", color=INK)); n = Node(x, y, w, cy + size * 0.72 - y, "tokens", "box"); return n


def tree(self, x, y, spec, widths, row=13.5, h=11.0, gap=16.0, tones=None, size=None, group_gap=3.0):
    """Taxonomy from left to right with right-angle connectors. spec: nested dicts whose leaves are lists of strings; widths: box width per level; tones: tone per first-level branch.
    Returns {path tuple: Node}."""
    size = size or self.base - 0.5; pos, cur = {}, [y]; xs = [x + sum(widths[:i]) + gap * i for i in range(len(widths))]; tones = tones or ["blue", "orange", "green", "purple", "teal", "yellow"]
    def walk(name, sub, lvl, path, tone):
        kids = []
        if isinstance(sub, dict):
            for i, (k, v) in enumerate(sub.items()):
                if lvl == 0 and i: cur[0] += group_gap
                kids.append(walk(k, v, lvl + 1, path + (k,), tones[i % len(tones)] if lvl == 0 else tone))
        elif sub: kids = [walk(k, None, lvl + 1, path + (k,), tone) for k in sub]
        if kids: cy = (kids[0].cy + kids[-1].cy) / 2
        else: cy = cur[0] + h / 2; cur[0] += row
        nl = name.count("\n") + 1; hh = h + (nl - 1) * 1.17 * size
        n = self.box(xs[lvl], cy - hh / 2, widths[lvl], hh, name, tone if lvl else "gray", size=size, weight="bold" if lvl == 0 else "normal", fill="white" if not kids and self.look != "flat" else None); pos[path] = n
        if len(kids) == 1: self.link(n, kids[0], color=self._pale(tone if lvl else "gray")["line"], lw=0.7, head="none")
        elif kids: self.fan(n.r, [k.l for k in kids], trunk=n.x1 + gap * 0.45, color=self._pale("gray")["line"] if lvl == 0 else self._pale(tone)["line"], lw=0.7, head="none")
        return n
    (root, sub), = spec.items(); walk(root, sub, 0, (root,), "gray"); return pos


def timeline(self, x, y, w, rows, t0, t1, bar=6.0, row=9.6, names=42.0, ticks=None, unit="", size=None, axis=True, r=0.8):
    """Schedule, Gantt chart or gait diagram. rows: (name, [(start, end[, tone[, label]]), ...]).
    Returns (Node, X): X(t) is the canvas x of time t, and the Node's .bars[name] are the Nodes of that row's bars, for link()."""
    size = size or self.base - 0.5; done = {}
    if any(len(q) > 3 and q[3] for _, sp in rows for q in sp): bar, row = max(bar, 9.0), max(row, 12.0)          # room for names inside the bars
    X = lambda t: x + names + (w - names) * (t - t0) / (t1 - t0); yb = y + row * len(rows)
    for i, (nm, sp) in enumerate(rows):
        done[nm] = []; cy = y + row * (i + 0.5); self.text(x + names - 4, cy, nm, size, ha="right")
        self.line([(X(t0), cy), (X(t1), cy)], "#D3D7DD", 0.5, z=2, check=False)
        for q in sp:
            t = self._t(q[2] if len(q) > 2 and q[2] else "gray"); a, b = X(max(q[0], t0)), X(min(q[1], t1)); solid = self.look == "flat"
            fc = t["fill"] if solid else t["mid"] if self.look != "mono" else "#000000"; self._patch(_rrect(a, cy - bar / 2, b - a, bar, min(r, (b - a) / 2)), fc=fc, ec="none" if solid or self.look == "mono" else t["line"], lw=0.5, z=3)
            k = Node(a, cy - bar / 2, b - a, bar, f"bar of {nm}", "bar"); done[nm].append(k); self.marks.append(k)
            if len(q) > 3 and q[3]: self.text((a + b) / 2, cy, q[3], max(6.0, size - 0.5), ink_on(fc), z=5, box=k)
    if axis:
        self.line([(X(t0), yb), (X(t1), yb)], "#3A424D", 0.6, check=False)
        for t in ticks if ticks is not None else np.linspace(t0, t1, 5): self.line([(X(t), yb), (X(t), yb + 2.2)], "#3A424D", 0.6, check=False); self.text(X(t), yb + 7.4, f"{t:g}", size)
        if unit: self.text((X(t0) + X(t1)) / 2, yb + 16.0, unit, self.base)
    n = Node(x, y, w, row * len(rows), "timeline", "axes"); n.bars = done; return n, X


class iso:
    """Isometric projection with its origin at canvas point (ox, oy): P(x, y, z) -> canvas point. x runs to the lower right, y to the upper right, z up. s: points per unit."""
    def __init__(self, ox, oy, s=1.0, ax=30.0, ay=30.0):
        self.o, self.s, self.c = (ox, oy), s, (math.cos(math.radians(ax)), math.sin(math.radians(ax)), math.cos(math.radians(ay)), math.sin(math.radians(ay)))
    def __call__(self, x, y, z=0.0):
        cx, sx, cy, sy = self.c; return (self.o[0] + self.s * (x * cx + y * cy), self.o[1] + self.s * (x * sx - y * sy - z))


def slab(self, P, x, y, z, dx, dy, dz, tone="blue", top=None, lw=0.5, zo=3.0, edge=None, alpha=None):
    """Solid plate in an iso() projection: exploded sensors, layer stacks, circuit boards. top: colour of the upper face if it differs. Returns a Node; .top is the centre of its upper face,
    .right its right-hand corner at half height (start callouts there)."""
    t = self._t(tone) if self.look == "mono" else _tone(tone); b = np.array(mpl.colors.to_rgb(t["mid"])); f = lambda k: mpl.colors.to_hex(np.clip(b * k, 0, 1)); ec = edge or t["line"]
    F = [([(x, y, z), (x + dx, y, z), (x + dx, y, z + dz), (x, y, z + dz)], f(0.93)), ([(x + dx, y, z), (x + dx, y + dy, z), (x + dx, y + dy, z + dz), (x + dx, y, z + dz)], f(0.80)),
         ([(x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz)], top or mpl.colors.to_hex(b * 0.55 + 0.45))]
    pts = []
    for q, c in F: v = [P(*k) for k in q]; pts += v; self._patch(_P(v + [v[0]], [1, 2, 2, 2, 79]), fc=c, ec=ec, lw=lw, z=zo, alpha=alpha)
    xs, ys = zip(*pts); n = Node(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), "slab", "part"); n.top = P(x + dx / 2, y + dy / 2, z + dz); n.right = P(x + dx, y + dy, z + dz / 2)
    return n


def disc(self, P, x, y, z, r, h, tone="gray", hole=0.0, teeth=0, top=None, lw=0.5, zo=3.0, edge=None):
    """Round part in an iso() projection: a disc, a ring (hole: inner radius) or a gear (teeth: how many). Draw exploded views from the bottom up, each part with a higher zo.
    Returns a Node; .right and .left are the outermost points at half height, .top the centre of the upper face."""
    t = self._t(tone) if self.look == "mono" else _tone(tone); b = np.array(mpl.colors.to_rgb(t["mid"])); sh = lambda k: mpl.colors.to_hex(np.clip(b * k, 0, 1)); ec = edge or t["line"]; pitch = 2 * math.pi / max(teeth, 1)
    ring = lambda q: [(a, q) for a in np.linspace(0, 2 * math.pi, 97)[:-1]]
    O = [((k + f) * pitch, r * g) for k in range(teeth) for f, g in ((0, .90), (.14, 1.0), (.46, 1.0), (.60, .90))] if teeth else ring(r)
    def wall(C, keep, fc, clip=None):                      # the stretches of a vertical wall that face the reader, as one shape without inner lines
        v, c = [], []
        for (a0, r0), (a1, r1) in zip(C, C[1:] + C[:1]):
            p, q = (x + r0 * math.cos(a0), y + r0 * math.sin(a0)), (x + r1 * math.cos(a1), y + r1 * math.sin(a1)); n = (q[1] - p[1]) - (p[0] - q[0]) * 1.0
            if (n > 0) == keep: v += [P(*p, z), P(*q, z), P(*q, z + h), P(*p, z + h), P(*p, z)]; c += [1, 2, 2, 2, 79]
        self._patch(_P(v, c), fc=fc, ec=fc, lw=0.5, z=zo, clip=clip)
    at = lambda C, zz: [P(x + q * math.cos(a), y + q * math.sin(a), zz) for a, q in C]; T, B = at(O, z + h), at(O, z); wall(O, True, sh(0.82)); close = lambda V: (V + [V[0]], [1] + [2] * (len(V) - 1) + [79])
    xs = [p[0] for p in T]; i, j = int(np.argmin(xs)), int(np.argmax(xs)); front = [k for k in range(len(O)) if math.cos(O[k][0]) - math.sin(O[k][0]) > -0.02]; front.sort(key=lambda k: B[k][0])
    self._patch(_P([T[i], B[i]]), ec=ec, lw=lw, z=zo + 0.02); self._patch(_P([T[j], B[j]]), ec=ec, lw=lw, z=zo + 0.02); self._patch(_P([B[k] for k in front]), ec=ec, lw=lw, z=zo + 0.02)
    v, c = close(T)
    if hole:
        I = ring(hole); ti = at(I, z + h); mask = self._patch(_P(*close(ti)), ec="none", z=zo); wall(I, False, sh(0.70), clip=mask); q = self._patch(_P(at(I, z) + [at(I, z)[0]]), ec=ec, lw=lw, z=zo + 0.01, clip=mask); vi, ci = close(ti[::-1]); v, c = v + vi, c + ci
    self._patch(_P(v, c), fc=top or mpl.colors.to_hex(b * 0.55 + 0.45), ec=ec, lw=lw, z=zo + 0.03); ys = [p[1] for p in T + B]
    n = Node(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), "disc", "part"); n.right = (T[j][0], (T[j][1] + B[j][1]) / 2); n.left = (T[i][0], (T[i][1] + B[i][1]) / 2); n.top = P(x, y, z + h); return n


def bot(self, kind, x, y, s=8.0, theta=0.0, tone="gray", z=5, ghost=False):
    """Small robot seen from above, centred at (x, y), heading theta in degrees (counter-clockwise, 0 = right). kind: 'diff', 'car', 'quad' or 'boat'. s: length in points."""
    t = self._t(tone) if self.look == "mono" else _tone(tone); a = math.radians(theta); al = 0.35 if ghost else None; R = lambda u, v: (x + (u * math.cos(a) - v * math.sin(a)) * s, y - (u * math.sin(a) + v * math.cos(a)) * s)
    pol = lambda q, fc, ec=t["line"], lw=0.6, dz=0.0: self._patch(_P([R(*k) for k in q] + [R(*q[0])], [1] + [2] * (len(q) - 1) + [79]), fc=fc, ec=ec, lw=lw, z=z + dz, alpha=al)
    if kind == "diff":
        for v in (-1, 1): pol([(-.18, v * .5), (.18, v * .5), (.18, v * .38), (-.18, v * .38)], t["ink"], "none")
        self._patch(_P.circle((x, y), s * 0.42), fc=t["fill"], ec=t["line"], lw=0.7, z=z + 0.1, alpha=al); pol([(.34, 0), (.06, .17), (.06, -.17)], t["line"], "none", dz=0.2)
    elif kind == "car":
        for u in (-.32, .30):
            for v in (-.25, .25): pol([(u - .11, v - .05), (u + .11, v - .05), (u + .11, v + .05), (u - .11, v + .05)], t["ink"], "none")
        pol([(-.5, -.2), (.42, -.2), (.5, -.12), (.5, .12), (.42, .2), (-.5, .2)], t["fill"], dz=0.1); pol([(.05, -.15), (.22, -.12), (.22, .12), (.05, .15)], t["mid"], dz=0.2)
    elif kind == "quad":
        for u, v in ((.32, .32), (.32, -.32), (-.32, .32), (-.32, -.32)):
            self._patch(_P([R(0, 0), R(u, v)]), ec=t["ink"], lw=1.0, z=z, alpha=al); self._patch(_P.circle(R(u, v), s * 0.2), fc=t["fill"], ec=t["line"], lw=0.6, z=z + 0.1, alpha=al)
        pol([(.16, 0), (.04, .1), (-.13, .1), (-.13, -.1), (.04, -.1)], t["line"], "none", dz=0.2)
    elif kind == "boat": pol([(.5, 0), (.2, .2), (-.45, .18), (-.45, -.18), (.2, -.2)], t["fill"], dz=0.1); pol([(.12, .09), (-.2, .09), (-.2, -.09), (.12, -.09)], t["mid"], dz=0.2)
    else: raise ValueError(kind)
    return Node(x - s / 2, y - s / 2, s, s, kind, "part")


def callout(self, x, y, tx, ty, s, size=None, ha="left", lw=0.7, dot=True, color=INK, z=8):
    """Name of a part on a photograph or a render: right-angle leader with a white casing and the text on a white plate, so that it reads on any background.
    (x, y) lies on the part, (tx, ty) is the near end of the plate."""
    size = size or self.base - 0.5; w, h = self.measure(s, size); pts = [(x, y), (x, ty), (tx, ty)] if abs(y - ty) > 0.05 and abs(x - tx) > 0.05 else [(x, y), (tx, ty)]
    self._patch(_round_poly(pts, 0), ec="#FFFFFF", lw=lw + 1.3, z=z, cap="round"); self._patch(_round_poly(pts, 0), ec=color, lw=lw, z=z + 0.1, cap="butt")
    if dot: self.dot(x, y, 1.5, color, z=z + 0.2, ec="#FFFFFF", lw=0.6)
    pw, ph = w + 5.0, h + 4.2; n = Node(tx if ha == "left" else tx - pw if ha == "right" else tx - pw / 2, ty - ph / 2, pw, ph, s.replace("\n", " "), "plate")
    self._patch(_rrect(n.x, n.y, pw, ph, min(1.6, max(0.0, self.L["r"]))), fc="#FFFFFF", ec=color, lw=0.5, z=z + 0.3); self.text(n.cx, n.cy, s, size, color, z=z + 0.4, box=n, role="callout"); return n


for _f in (brace, circle, edge, plate, turns, strip, tree, timeline, slab, disc, bot, callout): setattr(Fig, _f.__name__, _f)


# ================================================================ helpers for axes
def _tip(ax, p, q, color, size=4.0, z=6):
    """Filled arrowhead at q, pointing from p to q (data coordinates)."""
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=f"-|>,head_length={size},head_width={size * 0.4}", mutation_scale=1, lw=0, color=color, shrinkA=0, shrinkB=0, zorder=z))


def contours(ax, X, Y, Z, levels=10, cmap="Blues", lines=True, color="white", lw=0.5, vmin=None, vmax=None):
    """Filled level sets with thin level lines, without the hairline seams that viewers show between vector bands. Returns the filled set (for cbar)."""
    c = ax.contourf(X, Y, Z, levels=levels, cmap=cmap, vmin=vmin, vmax=vmax, zorder=0)
    for q in [c] if hasattr(c, "set_edgecolor") else c.collections: q.set_edgecolor("face"); q.set_linewidth(0.2)
    if lines: ax.contour(X, Y, Z, levels=c.levels, colors=color, linewidths=lw, linestyles="solid", zorder=1)
    return c


def field(ax, X, Y, U, V, length=0.8, color=MUTED, lw=0.6, size=2.6, scale=None, z=2):
    """Vector field on a grid. length: arrow length as a fraction of the grid step; scale='norm' keeps relative lengths, None draws unit directions."""
    X, Y, U, V = (np.asarray(q, float) for q in (X, Y, U, V)); step = min(np.ptp(X) / max(1, X.shape[1] - 1), np.ptp(Y) / max(1, X.shape[0] - 1)); M = np.hypot(U, V); k = M / np.nanmax(M) if scale == "norm" else 1.0
    with np.errstate(invalid="ignore", divide="ignore"): dx, dy = U / M * k * step * length, V / M * k * step * length
    for x, y, a, b in zip(X.ravel(), Y.ravel(), dx.ravel(), dy.ravel()):
        if np.isfinite(a) and math.hypot(a, b) > 0.12 * step: ax.plot([x - a / 2, x + a * 0.28], [y - b / 2, y + b * 0.28], color=color, lw=lw, zorder=z, solid_capstyle="butt"); _tip(ax, (x - a / 2, y - b / 2), (x + a / 2, y + b / 2), color, size, z + 0.1)


def trail(ax, x, y, color=INK, lw=1.1, heads=(0.55,), size=4.2, start=True, end=None, ls="-", z=4, label=None, alpha=None):
    """Trajectory with arrowheads part-way along it (fractions of its length), an open disc where it starts and, if end is a marker, that marker where it stops."""
    x, y = np.asarray(x, float), np.asarray(y, float); ax.plot(x, y, color=color, lw=lw, ls=ls, zorder=z, label=label, alpha=alpha); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    for h in heads:
        i = int(np.clip(np.searchsorted(s, h * s[-1]), 1, len(x) - 1)); j = max(0, i - max(1, len(x) // 60)); _tip(ax, (x[j], y[j]), (x[i], y[i]), color, size, z + 0.1)
    if start: ax.plot(x[0], y[0], "o", ms=3.4, mfc="white", mec=color, mew=0.9, zorder=z + 0.2)
    if end: ax.plot(x[-1], y[-1], end, ms=4.2 if end != "*" else 6.5, color=color, mec="white", mew=0.5, zorder=z + 0.2)


def cov_ellipse(ax, mean, cov, k=2.0, color="#3F74B8", fill=0.14, lw=0.7, z=3, **kw):
    """k-sigma ellipse of a 2 x 2 covariance. Say in the caption which k it is and what share it holds (k = 2 holds 86% of a 2-D Gaussian)."""
    w, v = np.linalg.eigh(np.asarray(cov, float)[:2, :2]); a = math.degrees(math.atan2(v[1, 1], v[0, 1])); d = 2 * k * np.sqrt(np.maximum(w, 0))
    e = Ellipse(mean[:2], d[1], d[0], angle=a, facecolor=mpl.colors.to_rgba(color, fill), edgecolor=color, lw=lw, zorder=z, **kw); ax.add_patch(e); return e


def _kde(v, grid, bw=None):
    v = np.asarray(v, float); v = v[np.isfinite(v)]; bw = bw or 0.9 * min(v.std(ddof=1), np.subtract(*np.percentile(v, [75, 25])) / 1.34 or v.std(ddof=1)) * len(v) ** -0.2
    return np.exp(-0.5 * ((grid[:, None] - v[None]) / bw) ** 2).sum(1) / (len(v) * bw * math.sqrt(2 * math.pi))


def ridge(ax, data, grid, overlap=1.6, colors=None, bw=None, median=True, lw=0.8, names=True):
    """Stacked densities, first group on top. data: {name: values}. One height scale for all groups, so areas compare."""
    D = {k: _kde(v, grid, bw) for k, v in data.items()}; top = max(d.max() for d in D.values()); n = len(D); cyc = colors or [mpl.rcParams["axes.prop_cycle"].by_key()["color"][0]] * n
    for i, (k, d) in enumerate(D.items()):
        y = n - 1 - i; c = cyc[i] if not isinstance(cyc, dict) else cyc[k]; ax.fill_between(grid, y, y + d / top * overlap, color=c, alpha=0.30, lw=0, zorder=2 + i); ax.plot(grid, y + d / top * overlap, color=c, lw=lw, zorder=2.5 + i)
        ax.plot(grid[[0, -1]], [y, y], color="#B9C0C9", lw=0.5, zorder=2 + i)
        if median: m = float(np.median(data[k])); ax.plot([m, m], [y, y + np.interp(m, grid, d) / top * overlap], color=c, lw=1.0, zorder=2.6 + i)
    ax.set(yticks=range(n - 1, -1, -1), yticklabels=list(D) if names else [""] * n, ylim=(-0.12, n - 1 + overlap * 1.06), xlim=(grid[0], grid[-1])); ax.tick_params(axis="y", length=0, right=False); ax.tick_params(axis="x", top=False)
    for s in ("left", "right", "top"): ax.spines[s].set_visible(False)


def ecdf(ax, v, percent=True, **style):
    """Empirical cumulative curve: every observation shown, no bins to choose."""
    s = np.sort(np.asarray(v, float)); y = np.arange(1, len(s) + 1) / len(s) * (100 if percent else 1); return ax.plot(s, y, **style)[0]


def wilson(k, n, z=1.96):
    """(share, low, high) in per cent: 95% Wilson interval for k successes in n independent trials."""
    p = k / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * p, 100 * max(0.0, c - h), 100 * min(1.0, c + h)


def boot(values, cluster=None, stat=np.mean, B=4000, seed=0, level=95):
    """(estimate, low, high) by bootstrap. cluster: resample whole clusters (papers, subjects, scenes) when several values come from one."""
    v = np.asarray(values, float); rng = np.random.default_rng(seed); q = [(100 - level) / 2, 50 + level / 2]
    if cluster is None: s = [stat(v[rng.integers(0, len(v), len(v))]) for _ in range(B)]
    else:
        c = np.asarray(cluster); ids = np.unique(c); g = [v[c == i] for i in ids]; s = [stat(np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)]
    return float(stat(v)), *map(float, np.percentile(s, q))


def dots(ax, table, st, spread=0.27, zebra=True, ms=3.4, lw=0.9):
    """Dot-and-interval rows, one marker per series. table: {row: {series: (value, low, high)}}; st: {series: dict(color=, marker=)} as styles() returns it."""
    S = list(next(iter(table.values()))); n = len(S)
    for i, row in enumerate(table):
        if zebra and i: ax.axhline(i - 0.5, color="#D3D7DD", lw=0.5, zorder=0)
        for j, k in enumerate(S):
            if k not in table[row]: continue
            p, lo, hi = table[row][k]; y = i + (j - (n - 1) / 2) * spread * min(1, 3 / n); ax.plot([lo, hi], [y, y], color=st[k]["color"], lw=lw, zorder=3, solid_capstyle="butt")
            ax.plot(p, y, st[k].get("marker", "o"), ms=ms, color=st[k]["color"], mec="white", mew=0.4, zorder=4, clip_on=False)
    ax.set(ylim=(len(table) - 0.5, -0.5), yticks=range(len(table)), yticklabels=list(table)); ax.tick_params(axis="y", length=0, right=False); ax.spines["left"].set_visible(False); ax.spines["right"].set_visible(False)


def iqm(scores, B=2000, seed=0, level=95):
    """Interquartile mean over runs and tasks with a stratified bootstrap interval (Agarwal et al., NeurIPS 2021). scores: runs x tasks, already normalised."""
    S = np.asarray(scores, float); rng = np.random.default_rng(seed); n, m = S.shape
    f = lambda A: (lambda v, a: v[a:len(v) - a].mean())(np.sort(A, axis=None), int(0.25 * A.size))
    s = [f(S[rng.integers(0, n, (n, m)), np.arange(m)]) for _ in range(B)]; return float(f(S)), *map(float, np.percentile(s, [(100 - level) / 2, 50 + level / 2]))


def profile(scores, taus, B=500, seed=0, level=95):
    """Performance profile: share of runs scoring above each threshold, with a stratified bootstrap band. Returns (mean, low, high)."""
    S = np.asarray(scores, float); rng = np.random.default_rng(seed); n, m = S.shape; f = lambda A: (A[..., None] > taus).mean((0, 1))
    s = np.array([f(S[rng.integers(0, n, (n, m)), np.arange(m)]) for _ in range(B)]); return f(S), *np.percentile(s, [(100 - level) / 2, 50 + level / 2], axis=0)


def intervals(ax, est, colors, h=0.52, fmt=None):
    """Horizontal interval bars with the estimate as a black tick, best at the top as you order it. est: {name: (value, low, high)}."""
    for i, (k, (p, lo, hi)) in enumerate(est.items()):
        ax.barh(i, hi - lo, h, left=lo, color=colors[k], alpha=0.75, lw=0, zorder=3); ax.plot([p, p], [i - h / 2, i + h / 2], color="#111111", lw=1.3, zorder=4, solid_capstyle="butt")
        if fmt: note(ax, fmt.format(p), (hi, i), (3, 0))
    a, b = min(v[1] for v in est.values()), max(v[2] for v in est.values()); ax.set_xlim(a - 0.08 * (b - a), b + (0.30 if fmt else 0.08) * (b - a))
    ax.set(yticks=range(len(est)), yticklabels=list(est), ylim=(len(est) - 0.45, -0.55)); ax.tick_params(axis="y", length=0, right=False)


def heat(ax, M, rows=None, cols=None, cmap="Blues", vmin=None, vmax=None, fmt=None, size=None, gap=0.6, cols_top=False, skip=None):
    """Matrix with one readable number per cell when fmt is given (ink switches with the tint). skip: cells to leave blank, as a boolean mask. Returns the image (for cbar)."""
    M = np.asarray(M, float); im = ax.imshow(np.ma.masked_invalid(np.where(skip, np.nan, M) if skip is not None else M), cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto", interpolation="nearest"); size = size or max(6.0, mpl.rcParams["xtick.labelsize"] - 0.0)
    if gap:
        for i in range(M.shape[0] + 1): ax.axhline(i - 0.5, color="white", lw=gap, zorder=2)
        for j in range(M.shape[1] + 1): ax.axvline(j - 0.5, color="white", lw=gap, zorder=2)
    if fmt:
        for (i, j), v in np.ndenumerate(M):
            if np.isfinite(v) and not (skip is not None and skip[i][j]): note(ax, fmt.format(v), (j, i), (0, 0), ink_on(im.cmap(im.norm(v))), ha="center", size=size)
    ax.set(xticks=range(M.shape[1]) if cols is not None else [], yticks=range(M.shape[0]) if rows is not None else [])
    if cols is not None: ax.set_xticklabels(cols)
    if rows is not None: ax.set_yticklabels(rows)
    ax.tick_params(length=0, top=False, right=False)
    if cols_top: ax.xaxis.tick_top(); ax.xaxis.set_label_position("top"); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    return im


def cbar(im, ax, label="", ticks=None, width=0.035, pad=0.02, **kw):
    """Slim colour bar the height of its axes."""
    c = ax.figure.colorbar(im, ax=ax, fraction=width, pad=pad, aspect=28, ticks=ticks, **kw); c.outline.set_linewidth(0.5); c.outline.set_edgecolor("#7B8592"); c.ax.tick_params(length=1.8, width=0.5, direction="out", right=True)
    if label: c.set_label(label, labelpad=3)
    return c


def zoom(ax, box, xlim, ylim, lw=0.6, color=MUTED):
    """Inset that enlarges a region, tied to it by thin lines. box: (x, y, w, h) in axes fractions. Draw into the axes it returns, with the same colours."""
    a = ax.inset_axes(box, xlim=xlim, ylim=ylim); a.tick_params(labelsize=max(6.0, mpl.rcParams["xtick.labelsize"] - 0.5), pad=1.4, length=1.6)
    for s in a.spines.values(): s.set_visible(True); s.set_linewidth(lw); s.set_edgecolor(color)
    ax.indicate_inset_zoom(a, edgecolor=color, lw=lw, alpha=1); return a


def pareto(ax, x, y, low_x=True, high_y=True, color="#8A93A0", lw=0.9, shade=True, z=2):
    """Step line through the points no other point beats, with the dominated side shaded. Returns the indices on the front, in order of x."""
    x, y = np.asarray(x, float), np.asarray(y, float); sx, sy = (1 if low_x else -1), (1 if high_y else -1); o = np.lexsort((-sy * y, sx * x)); keep, best = [], -np.inf
    for i in o:
        if sy * y[i] > best: keep.append(int(i)); best = sy * y[i]
    xl, yl = ax.get_xlim(), ax.get_ylim(); px, py = x[keep], y[keep]; far = xl[1] if low_x else xl[0]; near = yl[0] if high_y else yl[1]
    X = np.r_[px[0], np.repeat(px[1:], 2), far]; Y = np.r_[py[0], np.column_stack([py[:-1], py[1:]]).ravel(), py[-1]] if len(px) > 1 else np.r_[py[0], py[0]]
    ax.plot(np.r_[px[0], X], np.r_[near, Y], color=color, lw=lw, ls=(0, (4, 1.6)), zorder=z)
    if shade: ax.fill_between(X, Y, near, color=color, alpha=0.10, lw=0, zorder=z - 1)
    ax.set_xlim(xl); ax.set_ylim(yl); return keep


def mark(ax, v, label=None, axis="x", color=MUTED, ls=(0, (1, 1.5)), lw=0.8, at=0.97, off=3, ha="left", z=1.5):
    """Threshold or turning point: a dotted line across the axes with its name beside it."""
    (ax.axvline if axis == "x" else ax.axhline)(v, color=color, lw=lw, ls=ls, zorder=z)
    if label: note(ax, label, (v, at) if axis == "x" else (at, v), (off if ha == "left" else -off, -4.0) if axis == "x" else (0, 5.0), _label_ink(color), ha=ha, coords=("data", "axes fraction") if axis == "x" else ("axes fraction", "data"))


def peak(ax, x, y, mode="max", color=None, drop=True, ms=4.6, z=6):
    """Mark the largest (mode='min': the smallest) value of a curve with a disc and, with drop=True, a dotted line down to the axis.
    Returns (x, y) of that point: print it, and quote those numbers in the caption."""
    x, y = np.asarray(x, float), np.asarray(y, float); i = int(np.nanargmax(y) if mode == "max" else np.nanargmin(y)); color = color or _tc.accent()
    if drop: ax.plot([x[i], x[i]], [ax.get_ylim()[0], y[i]], color=color, lw=0.8, ls=(0, (1, 1.5)), zorder=z - 4, scaley=False)
    ax.plot(x[i], y[i], "o", ms=ms, color=color, mec="white", mew=0.6, zorder=z); return float(x[i]), float(y[i])


def crossing(x, a, b):
    """Where curve a - b changes sign, by linear interpolation: list of (x, y)."""
    x, a, b = (np.asarray(q, float) for q in (x, a, b)); d = a - b; out = []
    for i in np.where(np.sign(d[:-1]) * np.sign(d[1:]) < 0)[0]: t = d[i] / (d[i] - d[i + 1]); out.append((float(x[i] + t * (x[i + 1] - x[i])), float(a[i] + t * (a[i + 1] - a[i]))))
    return out


def scalebar(ax, length, label, loc=(0.05, 0.06), color=INK, lw=1.4):
    """Scale bar for a map drawn without axes. loc: left end, in axes fractions."""
    x0 = ax.get_xlim()[0] + loc[0] * np.ptp(ax.get_xlim()); y0 = ax.get_ylim()[0] + loc[1] * np.ptp(ax.get_ylim()); ax.plot([x0, x0 + length], [y0, y0], color=color, lw=lw, solid_capstyle="butt", zorder=8); note(ax, label, (x0 + length / 2, y0), (0, 6), color, ha="center")


def reliability(ax, conf, hit, bins=10, color="#3F74B8", gapc="#C8453C"):
    """Reliability diagram: accuracy per confidence bin with 95% Wilson intervals, gap to the diagonal tinted. Returns the expected calibration error in per cent."""
    conf, hit = np.asarray(conf, float), np.asarray(hit, float); e = np.linspace(0, 1, bins + 1); k = np.clip(np.digitize(conf, e) - 1, 0, bins - 1); ece = 0.0
    ax.plot([0, 100], [0, 100], color=MUTED, lw=0.7, ls=(0, (4, 1.6)), zorder=4)
    for i in range(bins):
        m = k == i; n = int(m.sum())
        if not n: continue
        a, c = 100 * hit[m].mean(), 100 * conf[m].mean(); ece += n / len(conf) * abs(a - c); x = 100 * (e[i] + e[i + 1]) / 2; w = 100 / bins * 0.92
        ax.bar(x, a, w, color=color, alpha=0.80, lw=0, zorder=2); ax.bar(x, c - a, w, bottom=a, color=gapc, alpha=0.22, lw=0, zorder=2.1)
        if n >= 5: _, lo, hi = wilson(hit[m].sum(), n); ax.plot([x, x], [lo, hi], color=INK, lw=0.7, zorder=5)
    ax.set(xlim=(0, 100), ylim=(0, 100)); return ece
