"""Editable copies of a canvas: .svg, .pptx and .drawio. Called by Fig.export() and Fig.save(also=[...]).

    .svg     live text; every shape sits in a group named after its part (Illustrator, Inkscape, Figma)
    .pptx    native shapes and text; connectors are glued to their boxes and follow when a box is moved (needs python-pptx)
    .drawio  native cells; edges know their source and target, formulas stay LaTeX

The PDF stays the file for the paper. Plots placed on the canvas go into .pptx and .drawio as pictures: change them in fig.py.
"""
from __future__ import annotations
import base64, html, io, math, pathlib, re
import numpy as np
import matplotlib as mpl

_EMU = 12700                                                              # per point
_SYM = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π",
        "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
        "times": "×", "cdot": "·", "cdots": "⋯", "ldots": "…", "dots": "…", "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔", "Rightarrow": "⇒", "mapsto": "↦", "in": "∈", "notin": "∉", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠",
        "approx": "≈", "sim": "∼", "propto": "∝", "infty": "∞", "partial": "∂", "nabla": "∇", "sum": "∑", "prod": "∏", "int": "∫", "pm": "±", "oplus": "⊕", "otimes": "⊗", "odot": "⊙", "circ": "∘", "ast": "∗", "star": "⋆", "mid": "|", "vert": "|", "Vert": "‖", "|": "‖",
        "ell": "ℓ", "top": "⊤", "bot": "⊥", "cup": "∪", "cap": "∩", "subset": "⊂", "subseteq": "⊆", "forall": "∀", "exists": "∃", "emptyset": "∅", "langle": "⟨", "rangle": "⟩", "prime": "′", "dagger": "†", "equiv": "≡", "ll": "≪", "gg": "≫", "wedge": "∧", "vee": "∨", "setminus": "∖",
        "quad": " ", "qquad": "  ", ",": " ", ";": " ", ":": " ", " ": " ", "!": "", "{": "{", "}": "}", "%": "%", "&": "&", "_": "_", "#": "#", "$": "$", "max": "max", "min": "min", "log": "log", "exp": "exp", "arg": "arg", "sup": "sup", "inf": "inf", "lim": "lim", "sin": "sin", "cos": "cos", "left": "", "right": "", "big": "", "Big": ""}
_ACC = {"hat": "\u0302", "widehat": "\u0302", "tilde": "\u0303", "widetilde": "\u0303", "bar": "\u0304", "overline": "\u0304", "vec": "\u20d7", "dot": "\u0307"}
_BB = dict(zip("CHNPQRZ", "ℂℍℕℙℚℝℤ")); _CAL = {c: chr(0x1D49C + i) for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}; _CAL.update(B="ℬ", E="ℰ", F="ℱ", H="ℋ", I="ℐ", L="ℒ", M="ℳ", R="ℛ")
_UP = {"max", "min", "log", "exp", "arg", "sup", "inf", "lim", "sin", "cos"}


# ---------------------------------------------------------------- one label -> runs of plain characters
def runs(s):
    """'Encoder $E_\\theta$' -> [(text, italic, level, bold)], level +1 for superscripts and -1 for subscripts."""
    out = []

    def put(t, it, lv, bf):
        if t and out and out[-1][1:] == (it, lv, bf): out[-1] = (out[-1][0] + t, it, lv, bf)
        elif t: out.append((t, it, lv, bf))

    def group(t, i):                                                      # the argument that starts at i
        while i < len(t) and t[i] == " ": i += 1
        if i >= len(t): return "", i
        if t[i] == "{":
            d, j = 1, i + 1
            while j < len(t) and d: d += {"{": 1, "}": -1}.get(t[j], 0); j += 1
            return t[i + 1:j - 1], j
        m = re.match(r"\\[A-Za-z]+|\\.", t[i:]); return (m.group(0), i + m.end()) if m else (t[i], i + 1)

    def math(t, lv=0, up=False, bf=False, cal=None):
        i = 0
        while i < len(t):
            c = t[i]
            if c in "_^": g, i = group(t, i + 1); math(g, lv or (-1 if c == "_" else 1), up, bf); continue
            if c in "{}": i += 1; continue
            if c == "'": put("′", False, lv, bf); i += 1; continue
            m = re.match(r"\\([A-Za-z]+|.)", t[i:])
            if m:
                k = m.group(1); i += m.end()
                if k in ("mathrm", "text", "mathsf", "operatorname", "textrm", "mathtt", "textnormal"): g, i = group(t, i); math(g, lv, True, bf)
                elif k in ("mathbf", "boldsymbol", "bm", "textbf"): g, i = group(t, i); math(g, lv, k in ("mathbf", "textbf"), True)
                elif k in ("mathcal", "mathscr"): g, i = group(t, i); put("".join(_CAL.get(q, q) for q in g), False, lv, bf)
                elif k == "mathbb": g, i = group(t, i); put("".join(_BB.get(q, q) for q in g), False, lv, bf)
                elif k in _ACC:
                    g, i = group(t, i); n = len(out); last = out[-1][0] if out else ""; math(g, lv, up, bf)
                    if len(out) > n or (out and out[-1][0] != last): out[-1] = (out[-1][0] + _ACC[k],) + out[-1][1:]
                elif k in ("frac", "dfrac", "tfrac"): a, i = group(t, i); b, i = group(t, i); math(a, lv, up, bf); put("/", False, lv, bf); math(b, lv, up, bf)
                elif k == "sqrt": g, i = group(t, i); put("√", False, lv, bf); math(g, lv, up, bf)
                else: put(_SYM.get(k, k), k in _SYM and _SYM[k].isalpha() and k[0].islower() and k not in _UP and not up, lv, bf)
                if m.group(1).isalpha() and i < len(t) and t[i] == " ": i += 1
                continue
            if c != " ": put("−" if c == "-" else c, c.isalpha() and not up, lv, bf)
            elif up: put(" ", False, lv, bf)
            if c in "=<>+" and lv == 0: out[-1] = (out[-1][0][:-1] + f" {c} ",) + out[-1][1:]
            i += 1

    for k, piece in enumerate(re.split(r"(?<!\\)\$", str(s))):
        if k % 2: math(piece)
        else: put(piece.replace(r"\$", "$").replace(r"\%", "%"), False, 0, False)
    return out


# ---------------------------------------------------------------- shared
def _hex(c): return mpl.colors.to_hex(c)[1:].upper()


def _slug(s): return re.sub(r"[^A-Za-z0-9]+", "-", str(s)).strip("-").lower() or "part"


def _names(F):
    """Node -> the name its group gets: the contract's id where there is one, else its own label."""
    own = {id(n): k for k, v in F.bound.items() for n in v}
    if F.contract:
        from topconf_contract import Drawn
        own = {**{id(n): k for k, v in Drawn(F, F.contract).own.items() for n in v}, **own}
    used, out = {}, {}
    for n in F.nodes + F.groups + F.marks:
        b = own.get(id(n)) or _slug(re.sub(r"\$[^$]*\$", " ", n.name or n.kind)); used[b] = used.get(b, 0) + 1; out[id(n)] = b if used[b] == 1 else f"{b}-{used[b]}"
    return out


def _order(F):
    """Every primitive in painting order, including the few that were put on the axes directly."""
    seen = {id(a) for p in F.prims for a in [p.get("art"), *p.get("arts", ()), *(p.get("rec") or {}).get("ts", ())] if a is not None}; more = []
    for rec in F.texts:
        T = [t for t in rec["ts"] if t.get_text().strip()]
        if len(T) > 1 and not any(id(t) in seen for t in T) and max(t.get_position()[1] for t in T) - min(t.get_position()[1] for t in T) < 3 and all(t.get_ha() == "left" for t in T):
            t = T[0]; seen |= {id(q) for q in rec["ts"]}; B = [F._bbox(q) for q in T]; gap = [""] + [" " if b.x0 - a.x1 > 1.0 else "" for a, b in zip(B, B[1:])]
            more.append(dict(kind="text", x=t.get_position()[0], y=t.get_position()[1], pieces=[(g + q.get_text(), q.get_fontsize(), q.get_color(), q.get_fontweight(), q.get_fontstyle()) for g, q in zip(gap, T)], lines=[(rec["s"], rec["size"], rec["color"], "normal")], ha="left", va="baseline", rot=0, z=t.get_zorder(), style="normal", mono="Mono" in t.get_fontfamily()[0], rec=rec))
    for a in F.ax.texts:
        if id(a) not in seen and a.get_visible() and a.get_text().strip(): more.append(dict(kind="text", x=a.get_position()[0], y=a.get_position()[1], lines=[(a.get_text(), a.get_fontsize(), a.get_color(), a.get_fontweight())], ha=a.get_ha(), va="baseline", rot=a.get_rotation(), z=a.get_zorder(), style=a.get_fontstyle(), mono="Mono" in a.get_fontfamily()[0], rec=dict(ts=[a])))
    for a in F.ax.patches:
        if id(a) not in seen and a.get_visible(): e, f = a.get_edgecolor(), a.get_facecolor(); more.append(dict(kind="path", path=a.get_transform().transform_path(a.get_path()).transformed(F.ax.transData.inverted()), fc=mpl.colors.to_hex(f) if f[3] > 0 else "none", ec=mpl.colors.to_hex(e) if e[3] > 0 and a.get_linewidth() else "none", lw=a.get_linewidth(), z=a.get_zorder(), ls="-", alpha=None, cap="butt", art=a))
    for a in F.ax.lines:
        if id(a) not in seen and a.get_visible() and len(a.get_xdata()): from matplotlib.path import Path; more.append(dict(kind="path", path=Path(np.column_stack([a.get_xdata(), a.get_ydata()]).astype(float)), fc="none", ec=mpl.colors.to_hex(a.get_color()), lw=a.get_linewidth(), z=a.get_zorder(), ls="-", alpha=a.get_alpha(), cap=a.get_solid_capstyle(), art=a))
    return [p for _, _, p in sorted(((p["z"], i, p) for i, p in enumerate(F.prims + more)), key=lambda k: k[:2])]


def _front(n):
    """The face that carries the label: a stack or a document has copies behind it."""
    f = getattr(n, "front", None); return None if f is None else (f.x, f.y, f.w, f.h) if hasattr(f, "x1") else tuple(f)


def _is_circle(path):
    v, c = path.vertices, path.codes
    if c is None or len(v) != 26 or not all(k == 4 for k in c[1:-1]): return None
    e = path.get_extents(); return (e.x0, e.y0, e.width, e.height)


def _png(img):
    from PIL import Image
    A = np.asarray(img); A = A if A.dtype == np.uint8 else (np.clip(A, 0, 1) * 255).astype(np.uint8); b = io.BytesIO(); Image.fromarray(A).save(b, "PNG"); return b.getvalue()


def _axes_png(F, a, dpi=600):
    """One plot of the canvas as a transparent picture: (bytes, x, y, w, h) in points."""
    r = F.fig.canvas.get_renderer(); b = a.get_tightbbox(r).transformed(F.fig.dpi_scale_trans.inverted()).padded(1 / 72); hid = [q for q in F.fig.axes if q is not a and q.get_visible()]; fc = F.fig.get_facecolor()
    for q in hid: q.set_visible(False)
    buf = io.BytesIO(); F.fig.savefig(buf, format="png", dpi=dpi, bbox_inches=b, pad_inches=0, transparent=True)
    for q in hid: q.set_visible(True)
    F.fig.set_facecolor(fc); return buf.getvalue(), b.x0 * 72, F.H - b.y1 * 72, b.width * 72, b.height * 72


def export(F, path, scale=None):
    path = pathlib.Path(path); F.fig.canvas.draw(); f = {".svg": to_svg, ".pptx": to_pptx, ".drawio": to_drawio}.get(path.suffix.lower())
    if f is None: raise ValueError(f"{path.suffix}: use .svg, .pptx or .drawio")
    return f(F, path, scale)


# ---------------------------------------------------------------- SVG
def _d(path):
    """Path data; two decimals are a hundredth of a point."""
    V, C, i, o = path.vertices, path.codes if path.codes is not None else [1] + [2] * (len(path.vertices) - 1), 0, []
    while i < len(V):
        k = {1: 1, 2: 1, 3: 2, 4: 3}.get(C[i], 1); o.append({1: "M", 2: "L", 3: "Q", 4: "C"}.get(C[i], "Z") + ("" if C[i] == 79 else " ".join(f"{a:.2f},{b:.2f}" for a, b in V[i:i + k]))); i += k
    return "".join(o)


def _paint(p):
    ls = p.get("ls", "-"); o = f'fill="{"#" + _hex(p["fc"]) if p["fc"] != "none" else "none"}"'
    if p["ec"] != "none" and p["lw"]:
        o += f' stroke="#{_hex(p["ec"])}" stroke-width="{p["lw"]:g}" stroke-linecap="{p.get("cap") or "butt"}" stroke-linejoin="round"'
        if isinstance(ls, tuple): dash = " ".join(f"{v * p['lw']:.2f}" for v in ls[1]); o += f' stroke-dasharray="{dash}"'
    return o + (f' opacity="{p["alpha"]:g}"' if p.get("alpha") is not None else "")


def _axes_svg(F, a, k):
    """One plot as nested vector graphics: marks stay editable, its text becomes outlines so that it looks the same everywhere."""
    r = F.fig.canvas.get_renderer(); b = a.get_tightbbox(r).transformed(F.fig.dpi_scale_trans.inverted()).padded(1 / 72); hid = [q for q in F.fig.axes if q is not a and q.get_visible()]; fc = F.fig.get_facecolor(); buf = io.BytesIO()
    for q in hid: q.set_visible(False)
    with mpl.rc_context({"svg.fonttype": "path", "svg.hashsalt": f"plot{k}"}): F.fig.savefig(buf, format="svg", bbox_inches=b, pad_inches=0, transparent=True, metadata={"Date": None})
    for q in hid: q.set_visible(True)
    F.fig.set_facecolor(fc); t = buf.getvalue().decode(); t = t[t.index("<svg"):]; head = t[:t.index(">") + 1]; box = re.search(r'viewBox="([^"]+)"', head).group(1); t = re.sub(r"<metadata>.*?</metadata>", "", t[len(head):], flags=re.S)
    t = re.sub(r'(id="|url\(#|href="#)', lambda m: m.group(1) + f"p{k}-", t); return f'<svg x="{b.x0 * 72:.2f}" y="{F.H - b.y1 * 72:.2f}" width="{b.width * 72:.2f}" height="{b.height * 72:.2f}" viewBox="{box}" overflow="visible">{t}'


def to_svg(F, path, scale=None):
    """One group per part, connectors with the names of what they join, and live text with real letters instead of formula fonts."""
    nm = _names(F); out = []; fam = {"sans": "Arial, Helvetica, 'Liberation Sans', sans-serif", "serif": "'Times New Roman', Times, 'Liberation Serif', serif"}["serif" if any(k in F.fonts[0] for k in ("Times", "Serif", "Roman", "Termes")) else "sans"]
    mono = "'Liberation Mono', 'Courier New', monospace"; P = _order(F); open_ = [None]; n_ax = 0; used = set()

    def group(name):
        if name == open_[0]: return
        if open_[0] is not None: out.append("</g>")
        open_[0] = name
        if name is not None: out.append(f'<g id="{html.escape(name, True)}">' if name not in used else f'<g class="{html.escape(name, True)}">'); used.add(name)

    for p in P:
        own = p.get("own"); group(nm.get(id(own)) if own is not None else None)
        if p["kind"] == "path":
            rr, ci = getattr(p["path"], "_rr", None), _is_circle(p["path"])
            if p["fc"] == "none" and p["ec"] == "none": continue
            if rr: out.append(f'<rect x="{rr[0]:.2f}" y="{rr[1]:.2f}" width="{rr[2]:.2f}" height="{rr[3]:.2f}"' + (f' rx="{rr[4]:g}"' if rr[4] > .05 else "") + f" {_paint(p)}/>")
            elif ci: out.append(f'<ellipse cx="{ci[0] + ci[2] / 2:.2f}" cy="{ci[1] + ci[3] / 2:.2f}" rx="{ci[2] / 2:.2f}" ry="{ci[3] / 2:.2f}" {_paint(p)}/>')
            else: out.append(f'<path d="{_d(p["path"])}" {_paint(p)}/>')
        elif p["kind"] in ("link", "edge"):
            ends = "".join(f' data-{k}="{html.escape(nm.get(id(n), n.name or "point"), True)}"' for k, n in (("from", p["a"]), ("to", p["b"])) if n is not None); out.append(f'<g class="connector"{ends}>')
            for a in p["arts"]:
                f, e = a.get_facecolor(), a.get_edgecolor(); ls = {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (1.0, 1.3))}[p["style"]] if f[3] == 0 else "-"
                out.append(f'<path d="{_d(a.get_path())}" {_paint(dict(fc=mpl.colors.to_hex(f) if f[3] else "none", ec=mpl.colors.to_hex(e) if e[3] and a.get_linewidth() else "none", lw=a.get_linewidth(), ls=ls, cap="butt"))}/>')
            out.append("</g>")
        elif p["kind"] == "text":
            for (s, sz, c, w), t in zip(p["lines"], p["rec"]["ts"]) if not p["rot"] and not p.get("pieces") else [(p["lines"][0], p["rec"]["ts"][0])]:
                if not s.strip(): continue
                x, y = t.get_position(); T = ""; lv0 = 0
                if p.get("pieces"):
                    x, y = p["x"], p["y"]; w = "normal"
                    for s, sz, c, w1, st1 in p["pieces"]:
                        T += f'<tspan fill="#{_hex(c)}"' + (' font-weight="bold"' if w1 in ("bold", 600, 700) else "") + (' font-style="italic"' if st1 == "italic" else "") + ">"
                        for txt, it, lv, bf in runs(s): dy = {(0, 1): -.36, (0, -1): .16, (1, 0): .36, (-1, 0): -.16, (1, -1): .52, (-1, 1): -.52}.get((lv0, lv), 0) * sz; lv0 = lv; T += "<tspan" + (' font-style="italic"' if it else "") + (f' font-size="{sz * .7:.2f}"' if lv else "") + (f' dy="{dy:.2f}"' if dy else "") + f">{html.escape(txt)}</tspan>"
                        T += "</tspan>"
                    s = ""
                for txt, it, lv, bf in runs(s):
                    dy = {(0, 1): -.36, (0, -1): .16, (1, 0): .36, (-1, 0): -.16, (1, -1): .52, (-1, 1): -.52}.get((lv0, lv), 0) * sz; lv0 = lv; st = (' font-style="italic"' if it else "") + (' font-weight="bold"' if bf else "") + (f' font-size="{sz * .7:.2f}"' if lv else "") + (f' dy="{dy:.2f}"' if dy else ""); q = html.escape(txt); T += f"<tspan{st}>{q}</tspan>" if st else q
                rot = f' transform="rotate({-p["rot"]:g} {x:.2f} {y:.2f})"' if p["rot"] else ""; va = ' dominant-baseline="central"' if p["rot"] and p["va"] == "center" else ""
                out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz:g}" fill="#{_hex(c)}" text-anchor="{dict(center="middle", left="start", right="end")[p["ha"]]}"' + (' font-weight="bold"' if w in ("bold", 600, 700) else "") + (' font-style="italic"' if p["style"] == "italic" else "") + (f' font-family="{mono}"' if p["mono"] else "") + f'{rot}{va} xml:space="preserve">{T}</text>')
        elif p["kind"] == "image": out.append(f'<image x="{p["x"]:.2f}" y="{p["y"]:.2f}" width="{p["w"]:.2f}" height="{p["h"]:.2f}" preserveAspectRatio="none" href="data:image/png;base64,{base64.b64encode(_png(p["img"])).decode()}"/>')
        elif p["kind"] == "axes": n_ax += 1; group(None); out.append(_axes_svg(F, p["ax"], n_ax))
    group(None); bg = mpl.colors.to_hex(F.fig.get_facecolor())
    pathlib.Path(path).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{F.W:g}pt" height="{F.H:g}pt" viewBox="0 0 {F.W:g} {F.H:g}" font-family="{fam}">\n<rect id="background" width="{F.W:g}" height="{F.H:g}" fill="{bg}"/>\n' + "\n".join(out) + "\n</svg>\n", encoding="utf-8"); return path


# ---------------------------------------------------------------- PowerPoint
_NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


class _Slide:
    def __init__(self, F, k): self.F, self.k, self.n, self.ids, self.xml, self.names = F, k, 1, {}, [], _names(F); self.u = lambda v: int(round(v * k * _EMU))

    def id(self): self.n += 1; return self.n

    def paint(self, fc, alpha=None): return "<a:noFill/>" if fc in (None, "none") else f'<a:solidFill><a:srgbClr val="{_hex(fc)}">' + (f'<a:alpha val="{int(alpha * 100000)}"/>' if alpha is not None else "") + "</a:srgbClr></a:solidFill>"

    def line(self, c, lw, ls="-", head="none", cap="flat"):
        if c in (None, "none") or not lw: return "<a:ln><a:noFill/></a:ln>"
        d = "" if ls in ("-", "solid") else f'<a:custDash>{"".join(f"""<a:ds d="{int(a * 100000)}" sp="{int(b * 100000)}"/>""" for a, b in [ls[1][:2]])}</a:custDash>' if isinstance(ls, tuple) and ls[1][0] > 0.5 else '<a:prstDash val="sysDot"/>'
        t = 3.5 + 1.9 * max(0, lw - .8); z = min((("sm", 2), ("med", 3), ("lg", 5)), key=lambda q: abs(q[1] * max(lw, 2.0) - t))[0]; tip = '<a:{} type="triangle" w="' + z + '" len="' + z + '"/>'   # PowerPoint sizes heads as if a line were at least 2 pt
        return f'<a:ln w="{self.u(lw)}" cap="{cap}">{self.paint(c)}{d}<a:round/>' + (tip.format("headEnd") if head in ("start", "both") else "") + (tip.format("tailEnd") if head in ("end", "both") else "") + "</a:ln>"

    def text_body(self, lines, tag="p:txBody", style="normal", mono=False, anchor="ctr", algn="ctr", insets=(0, 0, 0, 0)):
        F = self.F; fam = F.mono[0] if mono else F.fonts[0]; fam = {"Liberation Sans": "Arial", "Liberation Serif": "Times New Roman", "Liberation Mono": "Courier New", "DejaVu Sans": "Arial", "Latin Modern Roman": "Cambria"}.get(fam, fam); P = []
        for L in lines:
            R = "".join("".join(f'<a:r><a:rPr lang="en-US" sz="{int(round(sz * self.k * 100))}" b="{int(bf or w in ("bold", "semibold", 600, 700))}" i="{int(it or style == "italic")}"' + (f' baseline="{30000 if lv > 0 else -25000}"' if lv else "") + f'>{self.paint(c)}<a:latin typeface="{html.escape(fam)}"/><a:ea typeface="Microsoft YaHei"/></a:rPr><a:t>{html.escape(t)}</a:t></a:r>' for t, it, lv, bf in runs(s)) for s, sz, c, w, style in (L if isinstance(L, list) else [(*L, style)]))
            P.append(f'<a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="100000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef></a:pPr>{R}</a:p>')
        i = [self.u(v) for v in insets]; return f'<{tag}><a:bodyPr wrap="none" lIns="{i[0]}" tIns="{i[1]}" rIns="{i[2]}" bIns="{i[3]}" anchor="{anchor}" rtlCol="0"><a:noAutofit/></a:bodyPr><a:lstStyle/>{"".join(P)}</{tag}>'

    def shape(self, x, y, w, h, geom, fill, line, name, body="", rot=0, node=None, tb=False):
        i = self.id()
        if node is not None: self.ids.setdefault(id(node), i)
        self.xml.append(f'<p:sp {_NS}><p:nvSpPr><p:cNvPr id="{i}" name="{html.escape(name, True)}"/><p:cNvSpPr{" txBox=" + chr(34) + "1" + chr(34) if tb else ""}/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm{f" rot={chr(34)}{int(rot * 60000) % 21600000}{chr(34)}" if rot else ""}><a:off x="{self.u(x)}" y="{self.u(y)}"/><a:ext cx="{max(0, self.u(w))}" cy="{max(0, self.u(h))}"/></a:xfrm>{geom}{fill}{line}</p:spPr>{body or "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang=" + chr(34) + "en-US" + chr(34) + "/></a:p></p:txBody>"}</p:sp>')
        return i

    def free(self, path, closed=True):
        """A matplotlib path as custom geometry: (x, y, w, h, xml)."""
        e = path.get_extents(); w, h = max(e.width, 1e-3), max(e.height, 1e-3); q = lambda v: f'<a:pt x="{self.u(v[0] - e.x0)}" y="{self.u(v[1] - e.y0)}"/>'; out = []; V, C = path.vertices, path.codes if path.codes is not None else [1] + [2] * (len(path.vertices) - 1); i = 0
        while i < len(V):
            c = C[i]
            if c == 1: out.append(f"<a:moveTo>{q(V[i])}</a:moveTo>"); i += 1
            elif c == 2: out.append(f"<a:lnTo>{q(V[i])}</a:lnTo>"); i += 1
            elif c == 3: out.append(f"<a:quadBezTo>{q(V[i])}{q(V[i + 1])}</a:quadBezTo>"); i += 2
            elif c == 4: out.append(f"<a:cubicBezTo>{q(V[i])}{q(V[i + 1])}{q(V[i + 2])}</a:cubicBezTo>"); i += 3
            else: out.append("<a:close/>"); i += 1
        return e.x0, e.y0, w, h, f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{self.u(w)}" h="{self.u(h)}"' + ("" if closed else ' fill="none"') + f'>{"".join(out)}</a:path></a:pathLst></a:custGeom>'

    def connector(self, p):
        """A right-angle connector as PowerPoint knows it, glued where it meets the middle of an edge; anything more winding becomes a free line."""
        pts, c = p["pts"], self.line(p["color"], p["lw"], {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (0.1, 1.9))}[p["style"]], p["head"]); (x0, y0), (x1, y1) = pts[0], pts[-1]; dx, dy = x1 - x0, y1 - y0; hor = [abs(b[1] - a[1]) < 0.05 for a, b in zip(pts, pts[1:])]; n = len(hor)
        g = rot = None; fh = fv = 0; adj = ""; W, H = abs(dx), abs(dy)
        if n == 1: g = "straightConnector1"; fh, fv = int(dx < 0), int(dy < 0)
        elif n == 2 and hor[0]: g = "bentConnector2"; fh, fv = int(dx < 0), int(dy < 0)
        elif n == 2: g = "bentConnector2"; W, H = abs(dy), abs(dx); rot, fh, fv = {(1, 1): (90, 0, 1), (0, 1): (90, 0, 0), (1, 0): (90, 1, 1), (0, 0): (270, 0, 1)}[(int(dx > 0), int(dy > 0))]
        elif n == 3 and hor[0] and abs(dx) > 3 and -1 <= (pts[1][0] - x0) / dx <= 2: g = "bentConnector3"; fh, fv = int(dx < 0), int(dy < 0); adj = (pts[1][0] - x0) / dx
        elif n == 3 and not hor[0] and abs(dy) > 3 and -1 <= (pts[1][1] - y0) / dy <= 2: g = "bentConnector3"; W, H = abs(dy), abs(dx); adj = (pts[1][1] - y0) / dy; rot, fh, fv = {(1, 1): (90, 0, 1), (0, 1): (90, 0, 0), (1, 0): (90, 1, 1), (0, 0): (270, 0, 1)}[(int(dx > 0), int(dy > 0))]
        if g is None:
            from matplotlib.path import Path
            x, y, w, h, geo = self.free(Path(pts), False); self.shape(x, y, w, h, geo, "<a:noFill/>", c, "connector"); return
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; glue = ""
        for tag, node, q in (("stCxn", p["a"], pts[0]), ("endCxn", p["b"], pts[-1])):
            if node is None or id(node) not in self.ids: continue
            side = next((i for i, m in enumerate(((node.cx, node.y), (node.x, node.cy), (node.cx, node.y1), (node.x1, node.cy))) if math.hypot(m[0] - q[0], m[1] - q[1]) < 0.6), None)
            if side is not None: glue += f'<a:{tag} id="{self.ids[id(node)]}" idx="{side * 2 if node.kind in ("op", "node") else side}"/>'
        i = self.id(); av = f'<a:avLst><a:gd name="adj1" fmla="val {int(adj * 100000)}"/></a:avLst>' if adj != "" else "<a:avLst/>"
        at = "".join(f' {k}="{v}"' for k, v in (("rot", rot and rot * 60000), ("flipH", fh), ("flipV", fv)) if v)
        self.xml.append(f'<p:cxnSp {_NS}><p:nvCxnSpPr><p:cNvPr id="{i}" name="connector"/><p:cNvCxnSpPr>{glue}</p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr><p:spPr><a:xfrm{at}><a:off x="{self.u(cx - W / 2)}" y="{self.u(cy - H / 2)}"/><a:ext cx="{self.u(W)}" cy="{self.u(H)}"/></a:xfrm><a:prstGeom prst="{g}">{av}</a:prstGeom>{c}</p:spPr></p:cxnSp>')


def to_pptx(F, path, scale=None):
    try: from pptx import Presentation
    except ImportError: raise SystemExit("the .pptx copy needs python-pptx: pip install python-pptx")
    from lxml import etree
    S = _Slide(F, scale or 1.0); prs = Presentation(); prs.slide_width, prs.slide_height = S.u(F.W), S.u(F.H); sl = prs.slides.add_slide(prs.slide_layouts[6]); tree = sl.shapes._spTree
    for q in list(sl.placeholders): q._element.getparent().remove(q._element)
    P = _order(F); inbox = {}; pics = []
    solo = {}                                                             # a plain box keeps its label inside, so that both move together
    for p in P:
        if p["kind"] == "text" and p.get("own") is not None and p["rot"] == 0 and p["rec"].get("box") is p["own"] and p["own"].kind in ("box", "op", "node", "badge", "token"): solo.setdefault(id(p["own"]), []).append(p)
    icons = {id(p["own"]) for p in P if p.get("own") is not None and p["own"].kind == "icon"}

    def body_of(n, x, y, w, h):
        T = solo.get(id(n), [])
        if len(T) != 1: return "", None
        t = T[0]; b = F._bbox(t["rec"])
        if t["ha"] != "center" or abs((b.x0 + b.x1) / 2 - (x + w / 2)) > 1.2: return "", None
        off = 2 * ((b.y0 + b.y1) / 2 - (y + h / 2))                       # keep a label that does not sit in the middle where it is
        return S.text_body(t["lines"], style=t["style"], mono=t["mono"], insets=(0, max(0, off), 0, max(0, -off))), t

    done = set()
    for p in P:
        if id(p) in done: continue
        n = p.get("own"); name = S.names.get(id(n), "shape") if n is not None else "shape"
        if p["kind"] == "path":
            e = p["path"].get_extents(); rr = getattr(p["path"], "_rr", None); ci = _is_circle(p["path"]); fill, ln = S.paint(p["fc"], p["alpha"]), S.line(p["ec"], p["lw"], p["ls"]); body = ""
            fx = _front(n) if n is not None else None
            front = n is not None and n.kind in ("box", "op", "node", "badge", "token") and (rr or ci) and p["alpha"] is None and e.width > 0.6 * (fx or (0, 0, n.w))[2] and e.height > 0.6 * (fx or (0, 0, 0, n.h))[3]
            if front:
                if fx is None or (abs(e.x0 - fx[0]) < .1 and abs(e.y0 - fx[1]) < .1):
                    body, t = body_of(n, e.x0, e.y0, e.width, e.height)
                    if t is not None: done.add(id(t))
            if ci: S.shape(*ci, '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>', fill, ln, name, body, node=n if front else None)
            elif rr:
                x, y, w, h, r = rr; geo = f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {int(min(50000, r / max(min(w, h), 1e-6) * 100000))}"/></a:avLst></a:prstGeom>' if r > 0.05 else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
                S.shape(x, y, w, h, geo, fill, ln, name, body, node=n if front else None)
            elif p["ec"] != "none" or p["fc"] != "none":
                x, y, w, h, geo = S.free(p["path"], p["fc"] != "none"); S.shape(x, y, w, h, geo, fill, ln, name)
        elif p["kind"] == "text":
            b = F._bbox(p["rec"]); L = p["lines"]
            if p["rot"]:
                w, h = (b.height, b.width) if abs(p["rot"]) % 180 == 90 else (b.width, b.height); S.shape((b.x0 + b.x1) / 2 - w / 2 - 1, (b.y0 + b.y1) / 2 - h / 2 - 1, w + 2, h + 2, '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', "<a:noFill/>", "", name, S.text_body(L), rot=-p["rot"], tb=True); continue
            if p.get("pieces"): S.shape(p["x"], p["y"] - .905 * L[0][1], b.width + 2, 1.15 * L[0][1], '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', "<a:noFill/>", "", "label", S.text_body([[*p["pieces"], ("", 1, "#000000", "normal", "normal")]], mono=p["mono"], anchor="t", algn="l"), tb=True); continue
            for (s, sz, c, w_), t in zip(L, p["rec"]["ts"]):               # one text box per line keeps every baseline where it is
                if not s.strip(): continue
                q = F._bbox(t); x, yb = t.get_position(); al = {"center": "ctr", "left": "l", "right": "r"}[p["ha"]]; w = q.width + 2; x0 = {"center": x - w / 2, "left": x, "right": x - w}[p["ha"]]
                S.shape(x0, yb - 0.905 * sz, w, 1.15 * sz, '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', "<a:noFill/>", "", name if n is not None else "label", S.text_body([(s, sz, c, w_)], style=p["style"], mono=p["mono"], anchor="t", algn=al), tb=True)
        elif p["kind"] == "link": S.connector(p)
        elif p["kind"] == "edge":
            from matplotlib.path import Path
            q = p["pts"]; x, y, w, h, geo = S.free(Path(q, [1, 3, 3]), False); S.shape(x, y, w, h, geo, "<a:noFill/>", S.line(p["color"], p["lw"], {"solid": "-", "dashed": (0, (3.0, 1.9)), "dotted": (0, (0.1, 1.9))}[p["style"]], p["head"]), "edge")
        elif p["kind"] in ("image", "axes"):
            d = (_png(p["img"]), p["x"], p["y"], p["w"], p["h"]) if p["kind"] == "image" else _axes_png(F, p["ax"]); S.xml.append(d + (name if p["kind"] == "image" else "plot",))
    for x in S.xml:
        if isinstance(x, tuple): q = sl.shapes.add_picture(io.BytesIO(x[0]), *(S.u(v) for v in x[1:5])); q.name = x[5]; q._element.nvPicPr.cNvPr.set("id", str(S.id()))
        else: tree.append(etree.fromstring(x))
    prs.save(str(path)); return path


# ---------------------------------------------------------------- draw.io
def to_drawio(F, path, scale=None):
    k = scale or 2.0; nm = _names(F); cells = []; ids = {}; n_ = [1]; esc = lambda s: html.escape(s, True); num = lambda v: f"{v * k:.2f}".rstrip("0").rstrip(".")

    def new(): n_[0] += 1; return f"c{n_[0]}"
    def tex(s): return re.sub(r"(?<!\\)\$([^$]+)\$", lambda m: r"\(" + m.group(1) + r"\)", str(s))
    def col(c): return "none" if c in (None, "none") else "#" + _hex(c)
    fam = {"Liberation Sans": "Arial", "Liberation Serif": "Times New Roman"}.get(F.fonts[0], F.fonts[0])
    def words(lines): return "<br>".join(f'<span style="font-size:{num(sz)}px;color:{col(c)}{";font-weight:bold" if w in ("bold", 600, 700) else ""}">{html.escape(tex(s))}</span>' for s, sz, c, w in lines)
    def vertex(x, y, w, h, style, value="", i=None): i = i or new(); cells.append(f'<mxCell id="{i}" value="{esc(value)}" style="{esc(style)}" vertex="1" parent="1"><mxGeometry x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" as="geometry"/></mxCell>'); return i
    def dash(ls): return "" if ls in ("-", "solid") else f"dashed=1;dashPattern={max(1, round(ls[1][0]))} {round(ls[1][1])};" if isinstance(ls, tuple) else "dashed=1;"
    P = _order(F); lab = {}
    for p in P:
        if p["kind"] == "text" and p.get("own") is not None and not p["rot"] and p["ha"] == "center" and p["rec"].get("box") is p["own"]: lab.setdefault(id(p["own"]), []).append(p)
    done = set()
    for p in P:
        if id(p) in done: continue
        n = p.get("own")
        if p["kind"] == "path":
            e = p["path"].get_extents(); rr = getattr(p["path"], "_rr", None); ci = _is_circle(p["path"]); st = f'fillColor={col(p["fc"])};strokeColor={col(p["ec"])};strokeWidth={num(p["lw"])};{dash(p["ls"])}' + (f'opacity={int(p["alpha"] * 100)};' if p["alpha"] is not None else ""); val = ""
            fr = _front(n) if n is not None else None; main = n is not None and n.kind in ("box", "op", "node", "badge", "token") and (rr or ci) and p["alpha"] is None and id(n) not in ids and (fr is None and e.width > .6 * n.w and e.height > .6 * n.h or fr is not None and abs(e.x0 - fr[0]) < .1 and abs(e.y0 - fr[1]) < .1)
            if main and len(lab.get(id(n), [])) == 1:
                t = lab[id(n)][0]; b = F._bbox(t["rec"])
                if abs((b.x0 + b.x1) / 2 - (e.x0 + e.width / 2)) < 1.2 and abs((b.y0 + b.y1) / 2 - (e.y0 + e.height / 2)) < 2.5: val = words(t["lines"]); done.add(id(t))
            base = "html=1;whiteSpace=nowrap;align=center;verticalAlign=middle;fontFamily=" + fam + ";"
            if rr: x, y, w, h, r = rr; i = vertex(x, y, w, h, base + (f"rounded=1;absoluteArcSize=1;arcSize={num(2 * r)};" if r > .05 else "rounded=0;") + st, val)
            elif ci: i = vertex(*ci, "ellipse;" + base + st, val)
            elif p["fc"] == "none" and p["ec"] == "none": continue
            else:                                                          # anything else: its outline as a stencil-free SVG picture
                pad = p["lw"] / 2 + .2; d = _d(p["path"])
                w, h = e.width + 2 * pad, e.height + 2 * pad; svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{e.x0 - pad:.2f} {e.y0 - pad:.2f} {w:.2f} {h:.2f}" width="{w * k:.2f}" height="{h * k:.2f}"><path d="{d}" fill="{col(p["fc"])}" stroke="{col(p["ec"])}" stroke-width="{p["lw"]}" stroke-linecap="round" stroke-linejoin="round"' + (f' stroke-dasharray="{p["ls"][1][0] * p["lw"]:.2f} {p["ls"][1][1] * p["lw"]:.2f}"' if isinstance(p["ls"], tuple) else "") + (f' opacity="{p["alpha"]}"' if p["alpha"] is not None else "") + '/></svg>'
                i = vertex(e.x0 - pad, e.y0 - pad, w, h, "shape=image;imageAspect=0;image=data:image/svg+xml," + base64.b64encode(svg.encode()).decode() + ";"); continue
            if main: ids[id(n)] = i
        elif p["kind"] == "text":
            b = F._bbox(p["rec"]); al = p["ha"]; w = b.width + 4
            if p.get("pieces"): vertex(b.x0, b.y0 - 1, w, b.height + 2, f"text;html=1;whiteSpace=nowrap;align=left;verticalAlign=middle;spacing=0;fontFamily={'Courier New' if p['mono'] else fam};", "".join(words([q[:4]]) for q in p["pieces"])); continue
            x = {"center": (b.x0 + b.x1) / 2 - w / 2, "left": b.x0, "right": b.x1 - w}[al]
            vertex(x, b.y0 - 1, w, b.height + 2, f"text;html=1;whiteSpace=nowrap;align={al};verticalAlign=middle;spacing=0;fontFamily={'Courier New' if p['mono'] else fam};" + (f"rotation={-p['rot']};" if p["rot"] else ""), words(p["lines"]))
        elif p["kind"] in ("link", "edge"):
            q = p["pts"]; a, b = ids.get(id(p["a"])), ids.get(id(p["b"])); st = f"html=1;rounded=1;arcSize=6;strokeColor={col(p['color'])};strokeWidth={num(p['lw'])};endSize={num(3)};startSize={num(3)};endArrow={'blockThin' if p['head'] in ('end', 'both') else 'none'};startArrow={'blockThin' if p['head'] in ('start', 'both') else 'none'};endFill=1;startFill=1;" + ("dashed=1;dashPattern=3 2;" if p["style"] == "dashed" else "dashed=1;dashPattern=1 2;" if p["style"] == "dotted" else "")
            st += "edgeStyle=orthogonalEdgeStyle;" if p["kind"] == "link" else "edgeStyle=none;curved=1;"; mid = q[1:-1] if p["kind"] == "link" else ([q[1]] if abs(p["bend"]) > 1e-3 else [])
            for tag, n0, pt in (("exit", p["a"], q[0]), ("entry", p["b"], q[-1])):
                if p["kind"] == "link" and n0 is not None and id(n0) in ids: fx = _front(n0) or (n0.x, n0.y, n0.w, n0.h); st += f"{tag}X={min(1, max(0, (pt[0] - fx[0]) / fx[2])):.4f};{tag}Y={min(1, max(0, (pt[1] - fx[1]) / fx[3])):.4f};{tag}Dx=0;{tag}Dy=0;"
            g = "".join(f'<mxPoint x="{num(x)}" y="{num(y)}"/>' for x, y in mid)
            cells.append(f'<mxCell id="{new()}" style="{esc(st)}" edge="1" parent="1"' + (f' source="{a}"' if a else "") + (f' target="{b}"' if b else "") + f'><mxGeometry relative="1" as="geometry"><mxPoint x="{num(q[0][0])}" y="{num(q[0][1])}" as="sourcePoint"/><mxPoint x="{num(q[-1][0])}" y="{num(q[-1][1])}" as="targetPoint"/>' + (f'<Array as="points">{g}</Array>' if g else "") + "</mxGeometry></mxCell>")
        elif p["kind"] in ("image", "axes"):
            d = (_png(p["img"]), p["x"], p["y"], p["w"], p["h"]) if p["kind"] == "image" else _axes_png(F, p["ax"], 300); vertex(*d[1:], "shape=image;imageAspect=0;image=data:image/png," + base64.b64encode(d[0]).decode() + ";")
    body = "".join(cells); pathlib.Path(path).write_text(f'<mxfile host="topconf-figure"><diagram name="figure" id="f1"><mxGraphModel grid="0" page="1" pageScale="1" pageWidth="{num(F.W)}" pageHeight="{num(F.H)}" math="1" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram></mxfile>', encoding="utf-8"); return path
