"""ICML, full width (6.75 in): three space-time pictures on one scale, and what they cost at sampling time.

Claim: pairs drawn independently average to curved paths, which few-step samplers miss; optimal-transport pairs move in straight lines.
Data: data.npz, written by make_data.py (closed form in one dimension, no network).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); x, t = d["x"], d["t"]; IND, OT = "#C2570C", "#2C62A3"          # one colour per coupling, density in grey
F = Fig("icml", "full", height=131); TOP, H, LW, RW, PW, GAP = 16, 92, 10, 17, 80, 10; YL = (-3.7, 3.7); peak = d["P_ind"][-1].max()
GREYS = mpl.colors.LinearSegmentedColormap.from_list("g", ["#FFFFFF", "#DFE3E8", "#AEB6C0", "#6E7885"])


def panel(k, letter, title, P=None):
    x0 = 4 + k * (LW + PW + RW + GAP); F.tag(letter, title, x0, TOP); a = F.plot(x0 + LW, TOP, PW, H, frame="none"); a.set(xlim=(0, 1), ylim=YL)
    if P is not None: a.imshow((P / peak).T ** .6, extent=(0, 1, x[0], x[-1]), origin="lower", aspect="auto", cmap=GREYS, vmin=0, vmax=1, interpolation="bilinear", zorder=0); a.set(xlim=(0, 1), ylim=YL)
    for q, side, w in ((d["P_ind"][0], -1, LW), (d["P_ind"][-1], 1, RW)):                          # the two end distributions, lying on their sides
        s = F.plot(x0 + LW - w if side < 0 else x0 + LW + PW, TOP, w, H, frame="none"); s.set(ylim=YL, xlim=(1.06 * peak * w / RW, 0) if side < 0 else (0, 1.06 * peak)); s.fill_betweenx(x, 0, q, color="#C9CFD7", lw=0); s.plot(q, x, color="#6B7480", lw=0.7)
    a.plot([0, 0], YL, color="#6B7480", lw=0.6); a.plot([1, 1], YL, color="#6B7480", lw=0.6)
    F.text(x0 + LW, TOP + H + 8, "$t=0$", 6.5); F.text(x0 + LW + PW, TOP + H + 8, "$t=1$", 6.5); return a


a = panel(0, "a", "Independent pairs")
for p, q in d["pairs"]: a.plot([0, 1], [p, q], color=IND, lw=0.55, alpha=0.75); a.plot([0, 1], [p, q], "o", ms=1.7, color=IND, mew=0, clip_on=False, zorder=5)
b = panel(1, "b", "The flow they define", d["P_ind"]); T = np.linspace(0, 1, len(d["paths"]))
for y in d["paths"].T: b.plot(T, y, color=IND, lw=0.8)
c = panel(2, "c", "Optimal-transport pairs", d["P_ot"])
for p, q in zip(d["sel"], d["ot"]): c.plot([0, 1], [p, q], color=OT, lw=0.8)

# ---------------------------------------------------------------- what curvature costs
x0 = 4 + 3 * (LW + PW + RW + GAP) + 34; e = F.plot(x0, TOP, F.W - x0 - 6, H); tag(e, "d", "Error of Euler sampling"); N, W = d["N"], d["w2"]
e.plot(N, W, color=IND, lw=1.3, marker="s", ms=3.2); e.plot([1], [.0125], "o", ms=4.2, color=OT, clip_on=False, zorder=6)
e.set_xscale("log", base=2); e.set_yscale("log"); logticks(e, "x", [1, 4, 16, 64]); logticks(e, "y", [.03, .1, .3, 1, 3]); e.set(xlim=(.85, 160), ylim=(.0125, 3.4), xlabel="Number of steps", ylabel="$W_2$ to the data")
note(e, "Independent", (8, W[3]), (4, 7), IND); note(e, "Optimal transport:", (1, .0125), (6, 13.5), OT); note(e, "exact in one step", (1, .0125), (6, 6), OT)
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
