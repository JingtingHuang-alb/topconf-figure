"""ICML, full width (6.75 in): attention maps at three moments, tied to the loss and to what each head looks at.

Claim: the copying head of layer 2 appears between steps 80 and 160 in every run, and the loss falls with it.
Data: data.npz, written by make_data.py (a two-layer attention-only transformer on repeated random tokens, five seeds).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); R, EV, M = d["rec"], int(d["every"]), d["maps"].astype(float); n = M.shape[-1]; L = n // 2; T = np.arange(R.shape[1]) * EV; SHOW = [60, 120, 800]
HEAD, PREV, LOSS = "#17736F", "#8A7A1E", "#3A424D"; CM = mpl.colors.LinearSegmentedColormap.from_list("t", ["#F5F8F8", "#8CC5C1", "#17736F", "#0B3B39"]); CP = mpl.colors.LinearSegmentedColormap.from_list("p", ["#F9F8F2", "#D3C980", "#8A7A1E", "#473E0D"])
F = Fig("icml", "full", height=149); TOP, S, GX, GY = 17, 50, 7, 7; X = 41

# ---------------------------------------------------------------- (a) maps: rows are layers, columns are moments
F.tag("a", "Attention on one repeated string", X, TOP)
for i, (nm, cm) in enumerate((("Layer 1", CP), ("Layer 2", CM))):
    F.text(X - 6, TOP + i * (S + GY) + S / 2, nm, 7, ha="right")
    for j, k in enumerate(SHOW):
        a = F.plot(X + j * (S + GX), TOP + i * (S + GY), S, S, frame="boxed"); a.imshow(np.ma.masked_where(np.triu(np.ones((n, n)), 1) > 0, M[k // EV, i]), cmap=cm, vmin=0, vmax=1, interpolation="nearest"); a.set(xticks=[], yticks=[])
        for s in a.spines.values(): s.set_linewidth(0.5); s.set_color("#B9BEC6")
        if i == 1: F.text(X + j * (S + GX) + S / 2, TOP + 2 * S + GY + 8, f"Step {k}", 6.5)

# ---------------------------------------------------------------- (b) loss, (c) where the heads look
H = 2 * S + GY; x1 = X + 3 * S + 2 * GX + 38; w = 96
b = F.plot(x1, TOP, w, H); tag(b, "b", "Loss on the second copy"); c = F.plot(x1 + w + 37, TOP, w, H); tag(c, "c", "Attention on the target")
for q in R: b.plot(T[1:], q[1:, 0], color=LOSS, lw=0.8, alpha=0.75); c.plot(T[1:], 100 * q[1:, 2], color=HEAD, lw=0.9, alpha=0.8); c.plot(T[1:], 100 * q[1:, 1], color=PREV, lw=0.9, alpha=0.8)
for a in (b, c):
    a.set_xscale("log"); logticks(a, "x", [10, 30, 100, 300, 800]); a.set(xlim=(10, 800), xlabel="Training step"); a.axvspan(80, 160, color="#E4F0EF", lw=0, zorder=0)
b.set(ylim=(0, 3.8), yticks=[0, 1, 2, 3], ylabel="Cross-entropy (nats)"); c.set(ylim=(0, 100), yticks=[0, 50, 100], ylabel="Share (%)")
b.axhline(np.log(int(d["vocab"])), color=MUTED, lw=0.7, ls=(0, (3, 1.6))); note(b, "Guessing", (11, np.log(int(d["vocab"]))), (0, -7), MUTED)
b.plot(SHOW, R[0, [k // EV for k in SHOW], 0], "o", ms=3.8, color="white", mec=LOSS, mew=1.0, zorder=6, clip_on=False); note(c, "Layer 2", (175, 84), (0, 0), HEAD); note(c, "Layer 1", (330, 11), (0, 0), "#6B5E12")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
