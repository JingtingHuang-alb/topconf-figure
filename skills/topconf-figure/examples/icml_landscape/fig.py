"""ICML, full width (6.75 in), in the paper's own type: one stretch of training in the loss surface, and the sharpness that causes it.

Claim: gradient descent sharpens the loss until its largest curvature meets 2 / step size, then bounces across the valley while the loss keeps falling.
Data: data.npz, written by make_data.py (a small tanh network on 200 digit images, full-batch gradient descent).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); E = d["etas"]; COL = dict(zip((3, 5, 8), ("#7FA8DA", "#2F69B1", "#123A6B")))       # step size is ordered: one hue, light to dark
F = Fig("icml", "full", height=134, look="tex"); TOP, H = 16, 90

# ---------------------------------------------------------------- (a) the surface around sixty steps of the middle run
a = F.plot(17, TOP, 122, H); tag(a, "a", "Sixty steps in the valley"); Z = d["Z"]; lv = np.quantile(Z, np.linspace(0, 1, 13)); A, B = d["A"], d["B"]
GR = mpl.colors.LinearSegmentedColormap.from_list("g", ["#FFFFFF", "#D5DAE1", "#A9B2BD"]); contours(a, d["ga"], d["gb"], Z, lv, cmap=GR, color="#8892A0", lw=0.4)
a.plot(A, B, color=COL[5], lw=0.7, zorder=4); a.plot(A, B, "o", ms=2.1, color=COL[5], mew=0, zorder=5); a.plot(A[0], B[0], "o", ms=3.8, mfc="white", mec=COL[5], mew=0.9, zorder=6)
a.set(xticks=[], yticks=[], xlabel="Direction of progress", ylabel="Sharpest direction")

# ---------------------------------------------------------------- (b) sharpness, (c) loss
s = np.arange(d["sharp"].shape[1]) * int(d["every"]); b = F.plot(171, TOP, 128, H); tag(b, "b", "Sharpness $\\lambda_{\\max}(\\nabla^2 L)$")
for k, (m, c) in enumerate(COL.items()): b.axhline(m, color=c, lw=0.8, ls=(0, (1, 1.4)), zorder=2); b.plot(s, d["sharp"][k], color=c, lw=1.2, zorder=3); note(b, f"$2/\\eta={m}$", (3000, m), (4, 0))
q = d["start"]; b.plot([q, q + 60], [d["sharp"][1][q // 10]] * 2, color=OURS, lw=3, solid_capstyle="butt", zorder=5); note(b, "(a)", (q + 30, d["sharp"][1][q // 10]), (0, -8.5), OURS, ha="center")
b.set(xlim=(0, 3000), ylim=(0, 10), xticks=[0, 1000, 2000, 3000], yticks=[0, 3, 5, 8], xlabel="Step")
c = F.plot(367, TOP, 486 - 367 - 10, H); tag(c, "c", "Training loss")
for k, (m, col) in enumerate(COL.items()): c.plot(np.arange(3000), d["loss"][k], color=col, lw=0.8)
c.set_yscale("log"); c.set(xlim=(0, 3000), ylim=(5e-4, 1), xticks=[0, 1000, 2000, 3000], xlabel="Step"); logticks(c, "y", [.001, .01, .1, 1])
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
