"""NeurIPS, text width (5.50 in), saturated colours: the comparison of algorithms that Agarwal et al. (NeurIPS 2021) ask for.

Claim: the interquartile means put three algorithms within 0.04 of each other; the profiles show that one run in eleven of two of them has learnt nothing.
Data: data.npz, written by make_data.py (24 generated mazes, ten runs per algorithm and maze).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); S = {str(k): v for k, v in zip(d["algs"], d["scores"])}; T = d["steps"]; k = 9                      # k: the budget shown in (b) and (c)
ORD = ["Q + replay", "SARSA", "Q-learning", "Double Q", "Optimistic Q"]; COL = dict(zip(ORD, ("#B3372F", "#4477AA", "#228833", "#AA3377", "#8A7A1E"))); LS = dict(zip(ORD, ("-", (0, (5, 1.4)), "-", (0, (3, 1.2, 1, 1.2)), (0, (1.2, 1.2)))))
F = Fig("neurips", "full", height=119, look="flat"); TOP, H = 16, 76

a = F.plot(24, TOP, 104, H); tag(a, "a", "Sample efficiency")
for n in ORD: q = np.array([iqm(S[n][i], B=400) for i in range(len(T))]); a.fill_between(T, q[:, 1], q[:, 2], color=COL[n], alpha=0.18, lw=0); a.plot(T, q[:, 0], color=COL[n], ls=LS[n], lw=1.3)
mark(a, T[k]); a.set_xscale("log"); logticks(a, "x", [300, 1000, 3000, 10000]); a.set(xlim=(T[0], T[-1]), ylim=(-.1, 1.05), yticks=[0, .5, 1], xlabel="Environment steps", ylabel="Normalised score (IQM)")

b = F.plot(161, TOP, 104, H); tag(b, "b", f"Profile after {T[k] / 1000:.1f}k steps"); tau = np.linspace(0, 1, 101)
for n in ORD: m, lo, hi = profile(S[n][k], tau); b.fill_between(tau, 100 * lo, 100 * hi, color=COL[n], alpha=0.18, lw=0); b.plot(tau, 100 * m, color=COL[n], ls=LS[n], lw=1.3)
b.set(xlim=(0, 1), ylim=(0, 104), yticks=[0, 50, 100], xticks=[0, .5, 1], xlabel="Score threshold $\\tau$", ylabel="Runs above $\\tau$ (%)")

c = F.plot(318, TOP, F.W - 318 - 9, H); tag(c, "c", "IQM, 95% interval"); intervals(c, {n: iqm(S[n][k]) for n in ORD}, COL); c.set(xlim=(-.1, 1.05), xticks=[0, .5, 1], xlabel="Normalised score")
for s in c.get_yticklabels(): s.set_color(COL[s.get_text()])
F.save(OUT / "fig.pdf", preview=OUT / "fig.png"); print("budget", T[k], {n: tuple(round(v, 2) for v in iqm(S[n][k])) for n in ORD}, "share of runs below 0.05 (%):", {n: round(100 * float((S[n][k] < .05).mean())) for n in ORD})
