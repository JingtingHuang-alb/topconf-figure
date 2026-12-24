"""ICML, full width (6.75 in), in the paper's own type: a phase diagram and two cuts through it.

Claim: test error peaks along p = n, so near that line more features, or more samples, make things worse; a tuned ridge removes the peak.
Data: data.npz, written by make_data.py (minimum-norm regression on random ReLU features, 20 seeds).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); G, E, R, TR = d["G"], d["test"], d["ridge"], d["train"]; med = lambda A: np.median(A, 0); i = int(np.argmin(np.abs(G - 160)))
F = Fig("icml", "full", height=138, look="tex"); TOP, H = 16, 96; RED, BLUE, GREY = "#B2182B", "#0B5C9E", "#6B7480"; TK = [20, 40, 80, 160, 320, 640]
CM = mpl.colors.LinearSegmentedColormap.from_list("h", ["#FFFFFF", "#F6D9B8", "#DE7F4F", "#9E1F2E", "#3E0A1C"])

# ---------------------------------------------------------------- (a) error over the plane
a = F.plot(31, TOP, H, H); tag(a, "a", "Test error of the least-norm fit"); lg = np.log(G); ed = np.exp(np.r_[lg[0] - (lg[1] - lg[0]) / 2, (lg[1:] + lg[:-1]) / 2, lg[-1] + (lg[-1] - lg[-2]) / 2])
im = a.pcolormesh(ed, ed, med(E), cmap=CM, norm=mpl.colors.LogNorm(.08, 8), rasterized=True, zorder=0); a.set_xscale("log"); a.set_yscale("log"); logticks(a, "x", TK); logticks(a, "y", TK); a.set(xlim=ed[[0, -1]], ylim=ed[[0, -1]], xlabel="Features $p$", ylabel="Samples $n$"); a.minorticks_off()
a.axhline(G[i], color=INK, lw=0.8, ls=(0, (3.2, 2))); a.axvline(G[i], color=INK, lw=0.8, ls=(0, (1, 1.4))); note(a, "(b)", (G[-1], G[i]), (1, 6), ha="right"); note(a, "(c)", (G[i], G[-1]), (3.5, -4))
cx = F.plot(31 + H + 6, TOP, 5, H, frame="boxed"); cb = F.fig.colorbar(im, cax=cx); cb.outline.set_linewidth(0.5); cx.yaxis.set_major_locator(mpl.ticker.FixedLocator([.1, .3, 1, 3])); cx.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g")); cx.minorticks_off(); cx.tick_params(length=1.8, direction="out", left=False, right=True)

# ---------------------------------------------------------------- (b), (c) the two cuts
def cut(x, w, letter, title, take, xlabel, names):
    q = F.plot(x, TOP, w, H); tag(q, letter, title); T_, R_, S_ = (take(A) for A in (E, R, TR)); q.axvline(G[i], color=GREY, lw=0.8, ls=(0, (1, 1.5)), zorder=1)
    for A, col, ls, lw in ((S_, GREY, (0, (3.2, 1.6)), 0.9), (R_, BLUE, "-", 1.2), (T_, RED, "-", 1.4)): q.fill_between(G, *np.quantile(A, [.25, .75], axis=0), color=col, alpha=.16, lw=0); q.plot(G, np.median(A, 0), color=col, ls=ls, lw=lw)
    q.set_xscale("log"); q.set_yscale("log"); logticks(q, "x", TK); logticks(q, "y", [.1, 1, 10, 100]); q.minorticks_off(); q.set(xlim=(20, 640), ylim=(.04, 200), xlabel=xlabel)
    for s, xy, off, col, ha in names: note(q, s, xy, off, col, ha=ha)
    return q


b = cut(185, 126, "b", f"Fixed $n={G[i]}$", lambda A: A[:, i], "Features $p$", [("Test, least norm", (22, 4.5), (0, 0), RED, "left"), ("Test, tuned ridge", (640, .09), (-3, 0), BLUE, "right"), ("Train", (62, .062), (0, 0), GREY, "left")]); b.set_ylabel("Error")
c = cut(349, 126, "c", f"Fixed $p={G[i]}$", lambda A: A[:, :, i], "Samples $n$", [])
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
