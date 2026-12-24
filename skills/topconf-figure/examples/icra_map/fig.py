"""ICRA, full width (7.00 in): two maps drawn from the same laser scans, and the position error along the way.

Claim: closing the loop once turns 4.4 m of odometry drift into a map with single walls.
Data: data.npz, written by make_data.py (a simulated floor, no robot).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); G, O, X = d["truth"], d["odo"], d["opt"]
ODO, OPT, TRUE = "#B4560B", "#2C62A3", "#2B313A"      # one colour per estimate in all three panels; the true path is dark and dashed
F = Fig("icra", "full", height=130); TOP, H = 15, 112
XL, YL = (-1.8, 26.2), (-6.0, 16.4); W = H * np.ptp(XL) / np.ptp(YL)          # equal scale on both axes


def world(x, P, C, cloud, color, letter, title):
    a = F.plot(x, TOP, W, H, frame="none"); a.set(xlim=XL, ylim=YL); tag(a, letter, title)
    a.plot(*cloud.T, ".", ms=0.55, mew=0, color="#55606D", rasterized=True, zorder=2)
    a.plot(*G[:, :2].T, color=TRUE, lw=0.7, ls=(0, (3.2, 2)), zorder=3)
    for i in range(6, len(P) - 8, 13): cov_ellipse(a, P[i], C[i], 2, color, fill=0.16, lw=0.5, z=3.4)
    trail(a, P[:, 0], P[:, 1], color, lw=1.2, heads=(.12, .40, .64, .88), size=3.8, z=4)
    return a


a = world(3, O, d["cov_odo"], d["cloud_odo"], ODO, "a", "Wheel odometry alone")
end = O[-1, :2]; a.annotate("", end, G[-1, :2], arrowprops=dict(arrowstyle="<|-|>,head_length=2.6,head_width=1.2", mutation_scale=1, lw=0.8, color=OURS, shrinkA=0, shrinkB=0), zorder=6)
note(a, f"{d['err_odo'][-1]:.1f} m off", (end[0], -2.4), (5, 0), OURS)
b = world(3 + W + 10, X, d["cov_opt"], d["cloud_opt"], OPT, "b", "After closing the loop")
i, j = d["loops"][0]; b.plot(*X[[i, j], :2].T, "o", ms=3.4, mfc="none", mec=OURS, mew=0.9, zorder=7); b.plot([X[j, 0]] * 2, [X[j, 1] - .6, -1.5], color=OURS, lw=0.7, zorder=7); note(b, "Loop closed", (X[j, 0], -1.5), (0, -6), OURS, ha="center")
for q in (a, b): scalebar(q, 5, "5 m", loc=(.79, .03))

# ---------------------------------------------------------------- error along the path
x0 = 3 + 2 * W + 10 + 38; c = F.plot(x0, TOP, F.W - x0 - 5, H - 22); tag(c, "c", "Position error")
for P, C, col, nm in ((O, d["cov_odo"], ODO, "Odometry"), (X, d["cov_opt"], OPT, "Optimised")):
    s = 2 * np.sqrt(np.trace(C, axis1=1, axis2=2)); e = np.hypot(*(P[:, :2] - G[:, :2]).T); c.fill_between(d["dist"], 0, s, color=col, alpha=0.14, lw=0); c.plot(d["dist"], e, color=col, lw=1.3)
c.set(xlim=(0, d["dist"][-1]), ylim=(0, 6), xticks=[0, 20, 40], yticks=[0, 2, 4, 6], xlabel="Distance travelled (m)", ylabel="Error (m)")
note(c, "Odometry", (40, 4.35), (0, 0), ODO, ha="right"); note(c, "Optimised", (47, .72), (0, 0), OPT, ha="center")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
