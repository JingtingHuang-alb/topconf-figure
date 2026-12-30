"""Checks for topconf figures: geometry, form and, where the canvas carries a contract, content. Always look at the picture as well.

    check_canvas(fig_obj, path)            schematic drawn with topconf.Fig
    check_plot(mpl_fig, path, width_in)    results plot drawn with matplotlib
    check_file(path, width_in)             any finished PDF or PNG: size, Type 3 fonts, resolution
"""
from __future__ import annotations
import itertools, math, os, re, struct, sys
import numpy as np
import matplotlib as mpl
from matplotlib import colors as mc
from matplotlib.transforms import Bbox


# ---------------------------------------------------------------- colour maths
def _say(t):
    """Print; a console that cannot show a symbol (GBK on Windows, say) gets its code instead of a crash."""
    try: print(t)
    except UnicodeEncodeError: c = sys.stdout.encoding or "ascii"; print(t.encode(c, "backslashreplace").decode(c))


def _lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def luminance(c):
    r = _lin(mc.to_rgb(c)); return float(0.2126 * r[0] + 0.7152 * r[1] + 0.0722 * r[2])


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True); return (x + 0.05) / (y + 0.05)


# Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear RGB
CVD = {"deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
       "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]])}


def _lab(rgb_lin):
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    x = M @ np.clip(rgb_lin, 0, 1) / np.array([0.95047, 1.0, 1.08883]); f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def delta_e(a, b, sim=None):
    """CIE76 colour difference, optionally as seen with a colour-vision deficiency ('deutan', 'protan')."""
    la, lb = _lin(mc.to_rgb(a)), _lin(mc.to_rgb(b))
    if sim: la, lb = CVD[sim] @ la, CVD[sim] @ lb
    return float(np.linalg.norm(_lab(la) - _lab(lb)))


def _hue(c):
    import colorsys
    h, l, s = colorsys.rgb_to_hls(*mc.to_rgb(c)); return None if s < 0.18 or l > 0.97 or l < 0.08 else h * 360


# ---------------------------------------------------------------- helpers
def _ov(a, b, tol=0.4):
    return min(a.x1, b.x1) - max(a.x0, b.x0) > tol and min(a.y1, b.y1) - max(a.y0, b.y0) > tol


def _ink(F, d, t):
    """Where a line of text really has ink: matplotlib's box always leaves room for a 'p', which most labels do not use."""
    b = F._bbox(t); s = t.get_text()
    if "$" in s or t.get_rotation() or t.get_va() != "baseline": return b
    y, z = t.get_position()[1], t.get_fontsize(); return Bbox([[b.x0, y - (0.74 if re.search(r"[A-Zbdfhklt0-9ij()\u3400-\u9fff]", s) else 0.54) * z], [b.x1, y + (0.21 if re.search(r"[gjpqyQ,;()]", s) else 0.12 if re.search(r"[\u3400-\u9fff]", s) else 0.0) * z]])


def _nb(n, p=0.0):
    return Bbox([[n.x + p, n.y + p], [n.x1 - p, n.y1 - p]])


def _seg_hits(p, q, b, tol=0.6):
    """Axis-aligned segment against a box."""
    x0, x1, y0, y1 = min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])
    return x1 > b.x0 + tol and x0 < b.x1 - tol and y1 > b.y0 + tol and y0 < b.y1 - tol


def _seg_box(p, q, b, tol=0.3):
    """Any straight segment against a box shrunk by tol (Liang-Barsky)."""
    x0, x1, y0, y1 = b.x0 + tol, b.x1 - tol, b.y0 + tol, b.y1 - tol
    if x0 >= x1 or y0 >= y1: return False
    dx, dy, t0, t1 = q[0] - p[0], q[1] - p[1], 0.0, 1.0
    for d, lo, hi in ((dx, x0 - p[0], x1 - p[0]), (dy, y0 - p[1], y1 - p[1])):
        if abs(d) < 1e-9:
            if lo > 0 or hi < 0: return False
        else:
            a, z = sorted((lo / d, hi / d)); t0, t1 = max(t0, a), min(t1, z)
            if t0 > t1: return False
    return True


def _cross(p, q, u, v, tol=0.6):
    """Where a horizontal and a vertical stretch cross well inside both of them."""
    if abs(p[1] - q[1]) > 0.05: p, q, u, v = u, v, p, q
    if abs(p[1] - q[1]) > 0.05 or abs(u[0] - v[0]) > 0.05: return None
    x, y = u[0], p[1]
    return (x, y) if min(p[0], q[0]) + tol < x < max(p[0], q[0]) - tol and min(u[1], v[1]) + tol < y < max(u[1], v[1]) - tol else None


def _drawn(fig, r):
    """Every text that really appears: no tick labels outside the view, nothing from axes that are switched off."""
    hidden, out = set(), []
    for ax in fig.axes:
        for a in (ax.xaxis, ax.yaxis):
            on = ax.axison and a.get_visible() and ax.get_visible()
            shown = {id(z) for k_ in a._update_ticks() for z in (k_.label1, k_.label2)} if on else set()
            hidden |= {id(z) for z in a.get_ticklabels(which="both")} - shown
            if not on: hidden |= {id(a.label), id(a.offsetText)}
    for t in fig.findobj(mpl.text.Text):
        if not t.get_visible() or not t.get_text().strip() or id(t) in hidden: continue
        if t.axes is not None and not t.axes.get_visible(): continue
        b = t.get_window_extent(r)
        if b.width >= 0.5: out.append((t, b))
    return out


def _on_image(fig, xy, z=9e9):
    """Colour of the picture or heat map that lies under a display point, or None."""
    for ax in fig.axes:
        for im in reversed(ax.images):
            if im.get_array() is None or not im.get_visible(): continue
            x, y = ax.transData.inverted().transform(xy); x0, x1, y0, y1 = im.get_extent()
            u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
            if not (0 <= u < 1 and 0 <= v < 1): continue
            A = im.get_array(); i = int((v if im.origin == "lower" else 1 - v) * A.shape[0]); j = int(u * A.shape[1]); q = A[min(i, A.shape[0] - 1), min(j, A.shape[1] - 1)]
            if A.ndim == 2:
                if np.ma.is_masked(q) or not np.isfinite(float(q)): return None
                return mc.to_hex(im.cmap(im.norm(float(q))))
            q = np.asarray(q, float) / (255 if A.dtype.kind in "ui" else 1); return None if len(q) == 4 and q[3] < .5 else mc.to_hex(np.clip(q[:3], 0, 1))
    return None


def _curves(fig, r):
    """Notes inside a plot that a curve, a threshold line or a marker of the same axes runs through."""
    out = []; k = fig.dpi / 72
    for ax in fig.axes:
        T = [(t, b) for t in ax.texts if t.get_visible() and t.get_text().strip() for b in [mpl.text.Text.get_window_extent(t, r)] if b.width > 1]
        for l in ax.lines:
            if not l.get_visible() or not len(l.get_xdata()): continue
            P = l.get_transform().transform_path(l.get_path())
            for t, b in T:
                if t.get_zorder() < l.get_zorder() - 90: continue
                q = Bbox([[b.x0 + 0.6 * k, b.y0 + 0.18 * b.height], [b.x1 - 0.6 * k, b.y1 - 0.12 * b.height]])
                if q.width <= 0 or q.height <= 0: continue
                line = l.get_linestyle() not in ("None", "", " ") and l.get_linewidth() > 0 and P.intersects_bbox(q, filled=False)
                dot = l.get_marker() not in ("None", "", " ", None, ",") and ((P.vertices[:, 0] > q.x0) & (P.vertices[:, 0] < q.x1) & (P.vertices[:, 1] > q.y0) & (P.vertices[:, 1] < q.y1)).any()
                if line or dot: out.append((l.get_linewidth() >= 0.9 or dot, f"a {'line' if line else 'marker'} of its own plot runs through '{_short(t.get_text())}': move the note"))
    return out


def _words(ticks):
    """Tick labels that are names, not numbers: such an axis explains itself."""
    def num(z):
        try: float(z.replace("\u2212", "-").strip("$%xkMG ")); return True
        except ValueError: return False
    t = [q.get_text().strip() for q in ticks if q.get_text().strip()]
    return bool(t) and not any(num(z) for z in t)


def _short(s, n=26):
    s = s.replace("\n", " "); return s if len(s) <= n else s[:n - 1] + "..."


def check_file(path, width_in=None):
    out = []
    ext = os.path.splitext(str(path))[1].lower(); raw = open(path, "rb").read()
    if ext == ".pdf":
        m = re.search(rb"/MediaBox\s*\[\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)", raw)
        if m and width_in:
            w = (float(m.group(3)) - float(m.group(1))) / 72
            if abs(w - width_in) > 0.02: out.append(f"file is {w:.2f} in wide, the slot is {width_in:.2f} in: it would be rescaled and every size with it")
        t3 = raw.count(b"/Subtype /Type3") + raw.count(b"/Subtype/Type3")
        if t3: out.append(f"{t3} Type 3 font(s) embedded: ICML and IEEE reject them. Use a TrueType font and pdf.fonttype 42")
    elif ext == ".png":
        w = struct.unpack(">I", raw[16:20])[0]
        if width_in and w / width_in < 295: out.append(f"{w / width_in:.0f} dpi at the printed width: want 300 or more, or a PDF")
    return out


def _report(head, issues, notes=(), content=False):
    from topconf import __version__
    _say(f"[topconf {__version__}] {head}")
    for i in issues: _say("  FIX  " + i)
    for n in notes: _say("  look " + n)
    if not issues: print("  no geometric problem found" + (", and parts, arrows, labels and numbers match the contract" if content else "") + "; now look at the picture itself")
    return dict(ok=not issues, issues=list(issues), notes=list(notes))


# ---------------------------------------------------------------- does it look like a figure of a paper, or like a slide?
def _form(F, T, iss, notes):
    """Headlines, prose, walls of cards. The counts come from 97 method figures of the sample: the 29 that were rated 4 or 5 carry
    183 characters in the median and 492 at the 90th percentile, the 27 rated 1 or 2 carry 584 (references/evidence.md)."""
    if getattr(F, "_talk", False): return                          # a dialogue is text by nature
    words = lambda s: re.findall(r"[A-Za-z][A-Za-z'\-]+|[\u3400-\u9fff]{2}", re.sub(r"\$[^$]*\$", " ", s)); own = [(d, b) for d, b in T if d["role"] != "axes"]
    for d, b in own:
        n = len(words(d["s"]))
        if n >= 3 and b.y1 < 0.2 * F.H and b.width > 0.3 * F.W and d["size"] >= F.base + 0.9: iss.append(f"'{_short(d['s'], 40)}' is a headline: a figure in a paper has none, its caption says it")
        elif n >= 14: notes.append(f"'{_short(d['s'], 40)}' is a sentence of {n} words: draw it, cut it to a label, or give it to the caption")
    cards = [m for m in F.nodes if m.kind == "box" and sum(len(words(d["s"])) for d, _ in own if d["box"] is m) >= 9]
    if len(cards) >= 6: notes.append(f"{len(cards)} boxes hold a small paragraph each: a wall of cards explains nothing; show what happens between them")
    k = sum(len(re.sub(r"\s|\\[a-zA-Z]+|[${}^_]", "", d["s"])) for d, _ in own); A = F.W * F.H / 5184
    if k > 550 or (k > 250 and k / A > 55): notes.append(f"{k} characters of text, {k / A:.0f} per square inch: well-rated method figures carry about 180, nine in ten stay under 500")
    B = [m for m in F.nodes + F.groups if m.kind in ("box", "group")]
    depth = max([sum(_inside(m, o) and o is not m and (o.w * o.h > m.w * m.h * 1.02) for o in B) for m in B] or [0])
    if depth >= 4: notes.append(f"frames nested {depth + 1} deep: two levels are enough")


# ---------------------------------------------------------------- schematic
def check_canvas(F, path=None, min_pt=6.0):
    iss, notes = [], list(F.notes); F.fig.canvas.draw()
    T = []
    for d in F.texts:
        if not d["s"].strip(): continue
        T.append((d, F._bbox(d)))
    r = F.fig.canvas.get_renderer(); inv = F.ax.transData.inverted(); outer = []
    if F.axes:                                    # ticks, names and notes of plots placed on the canvas
        flip = lambda b: Bbox([[min(b.x0, b.x1), min(b.y0, b.y1)], [max(b.x0, b.x1), max(b.y0, b.y1)]])
        for t, b in _drawn(F.fig, r):
            if t.axes in F.axes: T.append((dict(ts=[t], s=t.get_text(), size=t.get_fontsize(), box=None, role="axes", color=mc.to_hex(t.get_color())), flip(b.transformed(inv))))
        for a in F.axes:
            b = a.get_tightbbox(r)
            if b is not None: outer.append(Node_like(flip(b.transformed(inv))))
    small = sorted({(round(d["size"], 1)) for d, _ in T if d["size"] < min_pt - 0.01})
    if small: iss.append(f"text at {small} pt: nothing in print goes below {min_pt:g} pt")
    if len({round(d["size"] * 2) / 2 for d, _ in T}) > 4: notes.append(f"{len({round(d['size'] * 2) / 2 for d, _ in T})} different text sizes; three carry a hierarchy")
    for (a, ba), (b, bb) in itertools.combinations(T, 2):
        if _ov(ba, bb): iss.append(f"text on text: '{_short(a['s'])}' and '{_short(b['s'])}'")
    close = {}
    for (a, ba), (b, bb) in itertools.combinations(T, 2):             # labels that nearly touch read as one
        if "axes" in (a["role"], b["role"]) or (a["box"] is not None and a["box"] is b["box"]) or "token" in (getattr(a["box"], "kind", ""), getattr(b["box"], "kind", "")): continue
        g = max(ba.x0, bb.x0) - min(ba.x1, bb.x1); same = min(ba.y1, bb.y1) - max(ba.y0, bb.y0) > 0.5 * min(ba.height, bb.height)
        if same and 0 <= g < 2.6 and not any(min(ba.x1, bb.x1) - 0.3 <= m.x <= max(ba.x0, bb.x0) + 0.3 or min(ba.x1, bb.x1) - 0.3 <= m.x1 <= max(ba.x0, bb.x0) + 0.3 for m in F.nodes): close[_short(a["s"], 18)] = f"'{_short(a['s'], 18)}' and '{_short(b['s'], 18)}' are only {g:.1f} pt apart and read as one label"
    notes += list(close.values())
    frames = [(p["path"]._rr, p.get("own")) for p in F.prims if p["kind"] == "path" and getattr(p["path"], "_rr", None) and p["ec"] != "none" and p["path"]._rr[2] > 14 and p["path"]._rr[3] > 9]
    for d, b in T:
        if d["role"] == "axes": continue
        L = [_ink(F, d, t) for t in d["ts"] if t.get_text().strip()]
        if d["role"] != "rich" and any(p.y1 > q.y0 + 0.25 for p, q in zip(L, L[1:]) if min(p.x1, q.x1) > max(p.x0, q.x0)): iss.append(f"the lines of '{_short(d['s'])}' run into each other: tall symbols need more room, set the lines one by one")
        if not L: continue
        i = Bbox([[min(q.x0 for q in L), min(q.y0 for q in L)], [max(q.x1 for q in L), max(q.y1 for q in L)]]); own = d["box"]
        for (x, y, w, h, _), o in frames:
            if own is not None and (o is own or own.x <= x + 0.1 and own.y <= y + 0.1 and own.x1 >= x + w - 0.1 and own.y1 >= y + h - 0.1): continue
            dx, dy = max(x - i.x1, i.x0 - x - w), max(y - i.y1, i.y0 - y - h); inner = min(i.x0 - x, x + w - i.x1, i.y0 - y, y + h - i.y1)
            if dx < -0.3 and dy < -0.3 and inner < -0.3 and not (i.x0 < x and i.x1 > x + w and i.y0 < y and i.y1 > y + h): iss.append(f"'{_short(d['s'])}' runs over the edge of a frame at ({x:.0f}, {y:.0f})"); break
            if 0 <= max(dx, dy) < 0.8 or 0 <= inner < 0.8: notes.append(f"'{_short(d['s'])}' touches the edge of a frame at ({x:.0f}, {y:.0f}): leave 2 pt"); break
    for d, b in T:
        for g in F.groups:                    # a label half inside a band belongs to neither side
            if d["box"] is None and _ov(b, _nb(g), 0.8) and not _inside(Node_like(b), g, 0.8) and not (b.x0 < g.x - 0.8 and b.x1 > g.x1 + 0.8): iss.append(f"'{_short(d['s'])}' lies across the edge of '{_short(g.name or 'a band')}'")
        if b.x0 < 0.3 or b.y0 < 0.3 or b.x1 > F.W - 0.3 or b.y1 > F.H - 0.3: iss.append(f"cut off by the canvas: '{_short(d['s'])}'")
        n = d["box"]
        if n is not None and n.kind != "badge":
            e = 0.5 if n.kind == "token" else 1.2; dx = max(n.x + e - b.x0, b.x1 - (n.x1 - e)); dy = max(n.y + 0.6 - b.y0, b.y1 - (n.y1 - 0.6))
            if n.kind == "op": dx -= 1.2; dy -= 1.5
            if dx > 0.05: iss.append(f"'{_short(d['s'])}' is {dx:.1f} pt too wide for its box")
            if dy > 0.05: iss.append(f"'{_short(d['s'])}' is {dy:.1f} pt too tall for its box")
            room = min(b.x0 - n.x, n.x1 - b.x1)
            if n.kind == "box" and 1.2 <= room < 3.4: notes.append(f"'{_short(d['s'])}' sits {room:.1f} pt from the side of its box: want 4")
        for m in F.nodes:
            if m is n or m.kind == "backdrop": continue
            if _ov(b, _nb(m), 0.6) and not (n is not None and (_inside(m, n) or _inside(n, m))): iss.append(f"'{_short(d['s'])}' lies on '{_short(m.name)}'")
        for m in F.marks:                         # icons fill about four fifths of their square
            q = 0.10 * m.w if m.kind == "icon" else 0.0
            if m is not n and _ov(b, _nb(m, q), 0.5): iss.append(f"'{_short(d['s'])}' lies on the {m.name}")
    for (tip, tail, W), (p, q, name) in itertools.product(F.heads, F.segs):
        if name != "line": continue
        u = (tip[0] - tail[0], tip[1] - tail[1]); v = (q[0] - p[0], q[1] - p[1])
        if abs(u[0] * v[1] - u[1] * v[0]) < 0.1 * math.hypot(*u) * max(math.hypot(*v), 1e-6): continue                 # the line that carries the head
        if _seg_box(p, q, Bbox([[min(tip[0], tail[0]) - (W / 2 if abs(u[0]) < abs(u[1]) else 0), min(tip[1], tail[1]) - (W / 2 if abs(u[1]) < abs(u[0]) else 0)], [max(tip[0], tail[0]) + (W / 2 if abs(u[0]) < abs(u[1]) else 0), max(tip[1], tail[1]) + (W / 2 if abs(u[1]) < abs(u[0]) else 0)]]), 0.25):
            notes.append(f"an arrow head covers a line at ({tip[0]:.0f}, {tip[1]:.0f}): make the arrow longer")
    # connectors
    for L in F.links:
        P = L["pts"]
        for p, q in zip(P, P[1:]):
            if min(abs(p[0] - q[0]), abs(p[1] - q[1])) > 0.05: iss.append(f"diagonal connector {L['name']}: route it with right angles")
            for m in F.nodes:
                if m is L["a"] or m is L["b"] or m.kind == "backdrop": continue
                if any(_inside(m, e) or _inside(e, m) for e in (L["a"], L["b"]) if e is not None): continue
                if _seg_hits(p, q, _nb(m)): iss.append(f"connector {L['name']} runs through '{_short(m.name)}'")
            for d, b in T:
                if d is L.get("label"): continue
                if d["box"] is not None and d["box"] in (L["a"], L["b"]): continue
                if _seg_hits(p, q, b, 0.2): iss.append(f"connector {L['name']} runs through the text '{_short(d['s'])}'")
        for e, pt in ((L["a"], P[0]), (L["b"], P[-1])):
            if e is None: continue
            on = min(abs(pt[0] - e.x), abs(pt[0] - e.x1), abs(pt[1] - e.y), abs(pt[1] - e.y1))
            if on > 0.35 or not (e.x - 0.35 <= pt[0] <= e.x1 + 0.35 and e.y - 0.35 <= pt[1] <= e.y1 + 0.35): iss.append(f"{L['name']}: an end does not touch the edge of '{_short(e.name)}'")
        tot = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(P, P[1:]))
        if L["head"] != "none" and tot < 7: notes.append(f"{L['name']} is only {tot:.1f} pt long: the head is all you see; leave 10 pt or more")
        jogs = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(P, P[1:])]
        if len(P) > 2 and min(jogs) < 3.5 and not L.get("part"): notes.append(f"{L['name']} has a {min(jogs):.1f} pt jog: line the boxes up or move the port")
    for L, M in itertools.combinations(F.links, 2):
        hit = next((x for p, q in zip(L["pts"], L["pts"][1:]) for u, v in zip(M["pts"], M["pts"][1:]) for x in [_cross(p, q, u, v)] if x), None)
        if hit: notes.append(f"connectors cross at ({hit[0]:.0f}, {hit[1]:.0f}): {L['name']} and {M['name']}; reroute one if you can")
    for p, q, name in F.segs:                     # vectors, dimensions, springs and free lines
        for d, b in T:
            if _seg_box(p, q, b): iss.append(f"a {name} runs through the text '{_short(d['s'])}'")
    for d, _ in T:
        if "\\frac" in d["s"] and d["size"] < 9: iss.append(f"'{_short(d['s'])}' uses \\frac: its digits print at about half size; write it as a/b")
    for bad, m in _curves(F.fig, r): (iss if bad else notes).append(m)
    # alignment
    B = [n for n in F.nodes if n.kind == "box" and n.w > 6 and n.h > 6]; seen = set()
    for a, b in itertools.combinations(B, 2):
        if _inside(a, b) or _inside(b, a): continue
        for k in ("x", "x1", "cx", "y", "y1", "cy", "w", "h"):
            v = abs(getattr(a, k) - getattr(b, k))
            if 0.12 < v < 1.6 and (k in ("w", "h") or not any(abs(getattr(a, q) - getattr(b, q)) <= 0.12 for q in (("x", "x1", "cx") if k in ("x", "x1", "cx") else ("y", "y1", "cy")))):
                key = (k, round(min(getattr(a, k), getattr(b, k)), 1))
                if key not in seen: seen.add(key); notes.append(f"nearly but not quite equal {dict(x='left edge', x1='right edge', cx='centre x', y='top edge', y1='bottom edge', cy='centre y', w='width', h='height')[k]}: '{_short(a.name, 18)}' and '{_short(b.name, 18)}' differ by {v:.1f} pt")
    for cy in sorted({round(n.cy, 1) for n in B}):                      # neighbours in one row
        R = sorted([n for n in B if abs(n.cy - cy) < 0.06 and not any(m is not n and _inside(n, m) for m in B)], key=lambda n: n.x)
        between = lambda a, b: any(m.x < b.x - 0.5 and m.x1 > a.x1 + 0.5 and m.y < min(a.y1, b.y1) and m.y1 > max(a.y, b.y) and not _inside(a, m) for m in [x._tc_node for x in F.axes] + F.marks + F.nodes if m is not a and m is not b)
        gaps = sorted({round((b.x - a.x1) * 2) / 2 for a, b in zip(R, R[1:]) if b.x - a.x1 > 0 and not between(a, b)})
        if len(R) >= 4 and len(gaps) > 2: notes.append(f"{len(gaps)} different gaps between neighbours in the row at y = {cy:g}: {', '.join(f'{g:g}' for g in gaps)} pt; two are enough")
    # what lies behind each label
    grey = []
    for d, b in T:
        cx, cy = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2
        under = [f for f in F.fills if f[2].x0 <= cx <= f[2].x1 and f[2].y0 <= cy <= f[2].y1 and f[0] < d["ts"][0].get_zorder()]
        back = max(under)[3] if under else mc.to_hex(F.fig.get_facecolor())
        if d["role"] == "axes":
            p = d["ts"][0].get_window_extent(r); q = _on_image(F.fig, ((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2)); back = q or back
        k = contrast(d["color"], back)
        if k < 4.5: (iss if k < 3 else notes).append(f"'{_short(d['s'])}' has contrast {k:.1f}:1 on {back}: want 4.5:1")
        r_, g_, b_ = mc.to_rgb(back)
        if max(r_, g_, b_) - min(r_, g_, b_) < 0.05 and 0.25 < (r_ + g_ + b_) / 3 < 0.985: grey.append(d["s"])
    if F.venue == "icml" and grey: notes.append(f"ICML asks for no text on grey; {len(grey)} labels sit on grey, e.g. '{_short(grey[0])}': use white or a pale colour")
    if F.thin: (iss if F.venue == "icml" else notes).append(f"lines of {min(F.thin):g} pt: ICML's floor is 0.5 pt")
    # colour
    hues = []
    for p in F.ax.patches:
        for c in (p.get_facecolor(), p.get_edgecolor()):
            if c[3] > 0.05:
                h = _hue(c)
                if h is not None and not any(min(abs(h - k), 360 - abs(h - k)) < 20 for k in hues): hues.append(h)
    if len(hues) > 5: notes.append(f"{len(hues)} hue families: more than four stop meaning anything")
    for kinds in F.kinds:                         # cells whose colour says what kind they are
        for (a, (ca, ma)), (b, (cb, mb)) in itertools.combinations(kinds.items(), 2):
            if ca != cb and ma == mb and abs(_grey(ca) - _grey(cb)) < 5: notes.append(f"'{_short(a)}' and '{_short(b)}' look the same in grey: add marks=, or give one of them a darker fill such as '#EFAE73'")
    # plots placed on the canvas
    if F.axes: _data_axes(F.fig, F.axes, r, iss, notes)
    # margins
    X = [n for n in F.nodes + F.groups] + [Node_like(b) for _, b in T] + outer
    if X:
        m = (min(n.x for n in X), min(n.y for n in X), F.W - max(n.x1 for n in X), F.H - max(n.y1 for n in X))
        if max(m) > 9: notes.append("unused margin (left, top, right, bottom): " + ", ".join(f"{v:.0f}" for v in m) + " pt")
        if min(m) < -0.2: iss.append("a shape is cut off by the canvas")
    _form(F, T, iss, notes)
    if F.fonts and F.fonts[0].startswith("DejaVu"): notes.append("no Arial, Helvetica, Times or Liberation font here, so DejaVu stands in: letters are about 15% wider than in print. Install Liberation fonts first")
    if path: iss += check_file(path, F.W / 72)
    head = f"{F.W / 72:.2f} x {F.H / 72:.2f} in, {len(F.nodes)} boxes, {len(F.links)} connector parts, {len(T)} labels"
    if F.contract:
        from topconf_contract import check_contract
        a, b, c = check_contract(F, T); iss += a; notes += b; head += "\n  " + c
    return _report(head, list(dict.fromkeys(iss)), list(dict.fromkeys(notes)), content=F.contract is not None)


class Node_like:
    def __init__(s, b): s.x, s.y, s.x1, s.y1 = b.x0, b.y0, b.x1, b.y1


def _grey(c):
    """Lightness (0 to 100) that a colour keeps on a black-and-white print."""
    y = luminance(c); return 116 * (y ** (1 / 3) if y > 0.008856 else 7.787 * y + 16 / 116) - 16


def _inside(a, b, tol=0.6):
    """a lies within b."""
    return a is not None and b is not None and a.x >= b.x - tol and a.y >= b.y - tol and a.x1 <= b.x1 + tol and a.y1 <= b.y1 + tol


# ---------------------------------------------------------------- results plot
def _data_axes(fig, axes, r, iss, notes):
    """What can go wrong with the data in axes, wherever they stand: names, zero, colours, legend."""
    for i, ax in enumerate(axes):
        if not ax.get_visible() or not ax.axison: continue
        if ax.get_label() == "<colorbar>": continue
        shared_x = any(ax.get_shared_x_axes().joined(ax, o) for o in fig.axes if o is not ax); shared_y = any(ax.get_shared_y_axes().joined(ax, o) for o in fig.axes if o is not ax)
        if not ax.get_xlabel() and not shared_x and len([q for q in ax.get_xticklabels() if q.get_text()]) and not _words(ax.get_xticklabels()): notes.append(f"axes {i}: no x label")
        if not ax.get_ylabel() and not shared_y and len([q for q in ax.get_yticklabels() if q.get_text()]) and not _words(ax.get_yticklabels()): notes.append(f"axes {i}: no y label")
        S = []
        for l in ax.lines:
            if l.get_label() and not l.get_label().startswith("_") and l.get_visible(): S.append((l.get_label(), l.get_color(), (l.get_marker() if l.get_marker() not in ("None", None, "") else "", str(l.get_linestyle()), str(getattr(l, "_unscaled_dash_pattern", "")))))
        for c in ax.containers:
            if isinstance(c, mpl.container.BarContainer) and c.get_label() and not c.get_label().startswith("_") and len(c.patches):
                S.append((c.get_label(), c.patches[0].get_facecolor(), ("bar", c.patches[0].get_hatch())))
                y0, y1 = ax.get_ylim() if c.orientation != "horizontal" else ax.get_xlim()
                if min(y0, y1) > 0 and ax.get_yscale() == "linear": iss.append(f"axes {i}: bars start at {min(y0, y1):g}, not at zero")
        for (na, ca, ka), (nb, cb, kb) in itertools.combinations(S, 2):
            d = min(delta_e(ca, cb), delta_e(ca, cb, "deutan"), delta_e(ca, cb, "protan"))
            if d < 12 and ka == kb: iss.append(f"axes {i}: '{na}' and '{nb}' cannot be told apart with a colour-vision deficiency (difference {d:.0f}) and share marker and dash")
        lg = ax.get_legend()
        if lg is not None:
            b = lg.get_window_extent(r); hit = 0
            for l in ax.lines:
                xy = l.get_transform().transform(np.column_stack([np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float)])) if len(l.get_xdata()) else np.zeros((0, 2))
                hit += int(((xy[:, 0] > b.x0) & (xy[:, 0] < b.x1) & (xy[:, 1] > b.y0) & (xy[:, 1] < b.y1)).sum())
            for p in ax.patches:
                if _ov(p.get_window_extent(r), b, 1): hit += 1
            if hit: iss.append(f"axes {i}: the legend covers data; use shared_legend() or end_labels()")


def check_plot(fig, path=None, width=None, min_pt=6.0):
    iss, notes = [], []; fig.canvas.draw(); r = fig.canvas.get_renderer(); k = 72 / fig.dpi; W, H = fig.bbox.width, fig.bbox.height
    texts = _drawn(fig, r)
    for t, _ in texts:
        if "\\frac" in t.get_text() and t.get_fontsize() < 9: iss.append(f"'{_short(t.get_text())}' uses \\frac: its digits print at about half size; write it as a/b")
    small = sorted({round(t.get_fontsize(), 1) for t, _ in texts if t.get_fontsize() < min_pt - 0.01})
    if small: iss.append(f"text at {small} pt: nothing in print goes below {min_pt:g} pt")
    for (a, ba), (b, bb) in itertools.combinations(texts, 2):
        if _ov(ba, bb, 0.8): iss.append(f"text on text: '{_short(a.get_text())}' and '{_short(b.get_text())}'")
    for t, b in texts:
        if b.x0 < -0.5 or b.y0 < -0.5 or b.x1 > W + 0.5 or b.y1 > H + 0.5: iss.append(f"cut off by the canvas: '{_short(t.get_text())}'")
    for bad, m in _curves(fig, r): (iss if bad else notes).append(m)
    _data_axes(fig, fig.axes, r, iss, notes)
    w = fig.get_figwidth()
    if width and abs(w - width) > 0.02: iss.append(f"figure is {w:.2f} in wide, the slot is {width:.2f} in")
    if path: iss += check_file(path, width)
    return _report(f"{w:.2f} x {fig.get_figheight():.2f} in, {len(fig.axes)} axes, {len(texts)} labels", list(dict.fromkeys(iss)), list(dict.fromkeys(notes)))
