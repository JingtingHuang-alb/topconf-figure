"""NeurIPS, text width (5.50 in): an architecture in three zooms, read from the bottom up; colour marks the one part that is new.

Claim: the model differs from a standard decoder only in the feed-forward layer, which sends each token to two of eight experts.
Schematic: no data. The bars in (c) show a shape, not measured weights.
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

F = Fig("neurips", "full", height=206, look="line"); NEW, OLD = "orange", "gray"; T, B, h = 21, 183, 13          # top and bottom of the frames, height of a small box
A0, A1, B0, B1, C0, C1 = 19, 81, 116, 216, 250, 392; HOT = TONES[NEW]["line"]


def wedge(x0, a, b, x1, fill): F._patch(mpl.path.Path([(x0, a), (x1, T), (x1, B), (x0, b), (x0, a)], [1, 2, 2, 2, 79]), fc=fill, z=0.4)
def frame(x0, x1, line): F.rect(x0, T, x1 - x0, B - T, fill="#FFFFFF", line=line, lw=0.8, r=3, z=1)


# ---------------------------------------------------------------- (a) model
F.tag("a", "Decoder", 4, T); cx, w = (A0 + A1) / 2, A1 - A0; tk = F.tokens(cx - 21.5, 187, 6, size=6, gap=1.4, tone=OLD); F.text(cx, 200, "Tokens", 6.5, MUTED)
emb = F.box(A0, 156, w, h, "Embedding", OLD); un = F.box(A0, 50, w, h, "Unembedding", OLD); y = lambda k: 80.4 + 13 * k
bars = [F.box(A0, y(k), w, 10.8, "Block $\\ell$" if k == 2 else "", OLD, size=6.5, fill="#D5D9DF" if k == 2 else None, lw=1.0 if k == 2 else None, name=f"block {5 - k}") for k in range(5)]
F.link(Port(cx, 187, "t"), emb.b); F.link(emb.t, bars[-1].b); F.link(bars[0].t, un.b); F.link(un.t, Port(cx, 34, "b")); F.text(cx, 28.5, "Next token", 6.5, MUTED); F.brace(A0 - 2, bars[0].y, A0 - 2, bars[-1].y1, "$L$", side="l", depth=4)

# ---------------------------------------------------------------- (b) one block
F.tag("b", "Block $\\ell$", B0, T); wedge(A1 + 1, bars[2].y, bars[2].y1, B0, "#F1F2F5"); frame(B0, B1, "#7B8592"); x, bw = B0 + 57, 68
n1, at, n2, moe = (F.box(x - bw / 2, v, bw, k, s, t) for v, k, s, t in ((156, h, "RMSNorm", OLD), (128, 16, "Self-attention", OLD), (91, h, "RMSNorm", OLD), (63, 16, "Sparse experts", NEW))); p1, p2 = F.op(x, 116.5, "+", 4.4), F.op(x, 50, "+", 4.4)
F.link(Port(x, 198, "t"), n1.b); F.link(n1.t, at.b); F.link(at.t, p1.b); F.link(p1.t, n2.b); F.link(n2.t, moe.b); F.link(moe.t, p2.b); F.link(p2.t, Port(x, 10, "b"))
for v, p in ((176, p1), (108.8, p2)): F.link(Port(x, v, "l"), p.l, via=[(B0 + 11, v), (B0 + 11, p.cy)])

# ---------------------------------------------------------------- (c) the new layer: the router gives every expert a weight, two of them run
F.tag("c", "Sparse experts", C0, T); wedge(moe.x1 + 1, moe.y, moe.y1, C0, "#FDF0E5"); frame(C0, C1, HOT); K, ew, gap = 6, 13.0, 4.0; W = K * ew + (K - 1) * gap; ex = C1 - 7 - W; mid = ex + W / 2
p, on, names = np.array([.06, .36, .05, .07, .42, .04]), (1, 4), ["1", "2", "3", "...", "7", "8"]; top = lambda k: 143 - 26 * p[k] / p.max()
router = F.box(ex, 151, W, h, "Router", NEW); E_ = [F.box(ex + k * (ew + gap), 83, ew, 22, s, NEW if k in on else OLD, solid=k in on, color=None if k in on else MUTED, pad=2, name=f"expert {k + 1}") for k, s in enumerate(names)]; S = F.op(mid, 55, "+", 4.8)
for k, e in enumerate(E_): F.rect(e.cx - 3, top(k), 6, 143 - top(k), fill=HOT if k in on else "#C9CED6", r=0.5, z=3)
F.line([(ex, 143), (ex + W, 143)], "#7B8592", 0.5, check=False); F.link(Port(mid, 198, "t"), router.b, "$h$", label_pos=.16); F.link(S.t, Port(mid, 10, "b"))
for k in on: F.link(Port(E_[k].cx, top(k) - 1.5, "t"), E_[k].b, color=HOT, lw=0.9); F.link(E_[k].t, S.l if E_[k].cx < mid else S.r)
for v, s in ((55, "Add"), (94, "Run two"), (130, "Weigh"), (157.5, "Route")): F.text(C0 + 7, v, s, 6.5, MUTED, ha="left")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
