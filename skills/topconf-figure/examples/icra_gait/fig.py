"""ICRA, full width (7.00 in): renders of one stride above the contacts and forces they show, all on one time axis.

Claim: the diagonal pairs carry the body in turn, and in the two short phases with four feet down the load passes from one pair to the other.
Data: data.npz and frames/, written by make_data.py (a Unitree Go2 model trotting at 0.8 m/s in MuJoCo).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); t, F3, W = d["phase"], d["F"], float(d["weight"]); A, B = "#2C62A3", "#B4560B"          # one colour per diagonal pair
LEG = ["Left front", "Right front", "Left hind", "Right hind"]; PAIR = [A, B, B, A]; ON = F3[..., 2] > 3
F = Fig("icra", "full", height=191); X0, X1 = 58, F.W - 13; X = lambda u: X0 + (X1 - X0) * u

# ---------------------------------------------------------------- renders, each centred over the instant it shows
w, c0, c1, r0, r1 = 108.0, 110, 1010, 170, 690; s = w / (c1 - c0); top = 3; ph = (r1 - r0) * s; bar = top + ph + 10
for i, u in enumerate(d["shots"]):
    cx = X(u); F.image(plt.imread(OUT / "frames" / f"{i}.png")[r0:r1, c0:c1], cx - w / 2, top, w, ph, r=0, border=None, name=f"frame {i}"); q = lambda a, b: (cx - w / 2 + (a - c0) * s, top + (b - r0) * s)
    for (a0, b0, a1, b1), col in zip(d["arrows"][i], PAIR):
        if b0 - b1 > 15: F.vec(*q(a0, b0), *q(a1, b1), color=col, lw=1.1)

# ---------------------------------------------------------------- contacts, then vertical force, on the same axis
row, h = 9.4, 6.0
for k, (n, col) in enumerate(zip(LEG, PAIR)):
    y = bar + row * (k + .5); F.text(X0 - 4, y, n, 6.5, ha="right"); F.line([(X0, y), (X1, y)], "#D8DCE1", 0.5, check=False); e = np.flatnonzero(np.diff(np.r_[0, ON[:, k].astype(int), 0]))
    for a, b in zip(e[::2], e[1::2]): F.rect(X(t[a]), y - h / 2, X(t[min(b, len(t) - 1)]) - X(t[a]), h, fill=col, r=0.8, z=3)
ya = bar + 4 * row + 6; a = F.plot(X0, ya, X1 - X0, 50); fz = F3[..., 2]
ker = np.hanning(9); ker /= ker.sum(); sm = lambda v: np.convolve(np.pad(v, 4, "edge"), ker, "valid")
for k, col, nm in (((0, 3), A, "Left front + right hind"), ((1, 2), B, "Right front + left hind")): v = sm(fz[:, k].sum(1)); a.fill_between(t, 0, v, color=col, alpha=0.13, lw=0); a.plot(t, v, color=col, lw=1.2)
a.axhline(W, color=INK, lw=0.7, ls=(0, (3.2, 2))); a.set(xlim=(0, 1), ylim=(0, 330), yticks=[0, 150, 300], xticks=[0, .25, .5, .75, 1], xlabel="Share of the stride", ylabel="Force (N)"); a.xaxis.set_major_formatter(mpl.ticker.PercentFormatter(1, 0))
four = ON.all(1); e = np.flatnonzero(np.diff(np.r_[0, four.astype(int), 0]))
for p, q in zip(e[::2], e[1::2]):
    if q - p > 6: F.rect(X(t[p]), bar - 1, X(t[min(q, len(t) - 1)]) - X(t[p]), ya + 50 - bar + 1, fill="#EEF0F3", z=0.6)
for u in d["shots"]: F.line([(X(u), top + ph + 2), (X(u), bar - 2)], MUTED, 0.6, check=False)
note(a, "Left front and right hind", (.30, 60), (0, 0), "#1F4B80", ha="center"); note(a, "Right front and left hind", (.80, 60), (0, 0), "#8A3F05", ha="center"); note(a, "Body weight", (.985, W), (0, 7), ha="right"); F.rect(X(.615), bar + 1, 50, row - 2, fill="#FFFFFF", z=2.2, r=0); F.text(X(.62), bar + row * .5, "Four feet down", 6.5, MUTED, ha="left")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png"); print("four feet down for", round(100 * four.mean(), 1), "% of the stride; largest summed force", round(float(fz.sum(1).max())), "N")
