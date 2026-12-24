"""NeurIPS, text width (5.50 in), in the paper's own type: two causal graphs and the estimates they license.

Claim: with a hidden common cause, regression keeps its bias at every sample size; front-door adjustment does not.
Data: data.npz, written by make_data.py (600 simulated data sets per sample size).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); N, E, T = d["N"], d["est"], float(d["truth"])
RED, BLUE, GREY = "#B2182B", "#0B5C9E", "#6B7480"     # biased path, identified path, the estimate nobody can compute
F = Fig("neurips", "full", height=126, look="tex"); TOP = 16


def graph(x0, letter, title, cut=False):
    F.tag(letter, title, x0, TOP); y, R = 78, 9; X, M, Y = (F.circle(x0 + k, y, R, s, shade=True) for k, s in ((14, "$X$"), (54, "$M$"), (94, "$Y$"))); U = F.circle(x0 + 54, 36, R, "$U$", ls=(0, (2.2, 1.5)))
    F.edge(U, X, color="#B9BEC6" if cut else RED, style="dotted" if cut else "solid", lw=0.9); F.edge(U, Y, color="#1A1A1A" if cut else RED, lw=0.9)
    F.edge(X, M, "$\\alpha$", color=BLUE, lw=1.1, side=-1); F.edge(M, Y, "$\\beta$", color=BLUE, lw=1.1, side=-1); return X, M, Y, U


X, M, Y, U = graph(5, "a", "Observed"); F.plate([X, M, Y, U], "$n$", pad=(5, 5, 5, 6))
g = 5 + 108 + 21; X2, M2, Y2, U2 = graph(g, "b", "Under $\\mathrm{do}(X=x)$", cut=True)
cx, cy = (X2.cx + U2.cx) / 2, (X2.cy + U2.cy) / 2; [F.line([(cx - 3, cy - 3 * k), (cx + 3, cy + 3 * k)], RED, 1.1, z=5, check=False) for k in (1, -1)]
F.plate([X2, M2, Y2, U2], "$n$", pad=(5, 5, 5, 6))
q = ["$\\mathbb{E}[Y\\,|\\,x]=(\\alpha\\beta+$", ("$\\delta$", dict(color=RED)), "$)\\,x$"]; w = F.measure("$\\mathbb{E}[Y\\,|\\,x]=(\\alpha\\beta+\\delta)\\,x$", 7)[0]
F.rich(59 - w / 2, 118, q, 7); F.text(g + 54, 118, "$\\mathbb{E}[Y\\,|\\,\\mathrm{do}(x)]=\\alpha\\beta\\,x$", 7)

# ---------------------------------------------------------------- estimates
x0 = g + 108 + 34; c = F.plot(x0, TOP, F.W - x0 - 47, 80); tag(c, "c", "Estimated effect of $X$ on $Y$")
for k, (col, nm, ls, mk) in enumerate(((RED, "Regression", "-", "s"), (BLUE, "Front door", "-", "o"), (GREY, "Back door", (0, (3, 1.6)), None))):
    m, lo, hi = E[k].mean(1), *np.quantile(E[k], [.025, .975], axis=1)
    if k < 2: c.fill_between(N, lo, hi, color=col, alpha=0.14, lw=0); c.plot(N, m, color=col, lw=1.2, marker=mk, ms=3, zorder=5 - k)
    else: [c.plot(N, q, color=col, lw=0.7, ls=ls, zorder=2) for q in (lo, hi)]
c.axhline(T, color="#1A1A1A", lw=0.7, zorder=1); c.set_xscale("log"); logticks(c, "x", [30, 100, 300, 1000, 3000])
c.set(xlim=(25, 3900), ylim=(0, 1.35), yticks=[0, .5, 1], xlabel="Sample size $n$", ylabel="Estimate")
R = E[0].mean(1)[-1]; note(c, "Regression", (3900, R), (4, 0), RED); note(c, "Front door", (3900, T), (4, 4.5), BLUE); note(c, "Truth", (3900, T), (4, -4.5)); note(c, "Back door, needs $U$", (3500, .16), (0, 0), GREY, ha="right")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
