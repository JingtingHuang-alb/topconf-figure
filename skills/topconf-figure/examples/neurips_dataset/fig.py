"""NeurIPS, text width (5.50 in): the examples themselves, from easy to hard, beside the statistics that order them.

Claim: the errors sit where handwriting is ambiguous, and 38 of 59 involve an eight or a nine.
Data: data.npz, written by make_data.py (scikit-learn's digits, ten-fold out-of-fold margins).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); X, y, m, o, C = d["images"], d["y"], d["margin"], d["other"], d["confusion"]
WRONG, BASE = "#C8453C", "#3F74B8"; F = Fig("neurips", "full", height=151); TOP, H = 16, 110; n, cell = 9, 11.0

# ---------------------------------------------------------------- (a) images by quantile of the margin, one row per class
x0 = 13; F.tag("a", "Digits from easy to hard", x0, TOP); q = np.linspace(1, 0, n) ** 1.7; mosaic = np.full((10 * 9, n * 9), 16.0)
for c in range(10):
    i = np.where(y == c)[0]; i = i[np.argsort(m[i])]; F.text(x0 - 6, TOP + cell * (c + .5), str(c), 6.5)
    for j, u in enumerate(q):
        k = i[int(round(u * (len(i) - 1)))]; mosaic[c * 9: c * 9 + 8, j * 9: j * 9 + 8] = 16 - X[k].astype(float)
        if m[k] <= 0: F.rect(x0 + j * cell - .55, TOP + c * cell - .55, cell - .1, cell - .1, line=WRONG, lw=0.9, z=5)
F.ax.imshow(np.kron(mosaic, np.ones((6, 6))), extent=(x0, x0 + n * cell, TOP + H, TOP), cmap="gray", vmin=0, vmax=16, interpolation="nearest", zorder=3)          # one picture, so no seams between the cells
F.ax.set_xlim(0, F.W); F.ax.set_ylim(F.H, 0); w = n * cell; F.vec(x0, TOP + H + 6.5, x0 + w, TOP + H + 6.5, lw=0.7, color=MUTED); F.text(x0, TOP + H + 15, "Largest margin", 6.5, MUTED, ha="left"); F.text(x0 + w, TOP + H + 15, "Smallest", 6.5, MUTED, ha="right")

# ---------------------------------------------------------------- (b) margins by class
a = F.plot(x0 + w + 26, TOP, 108, H); tag(a, "b", "Margin by class"); ridge(a, {str(c): m[y == c] for c in range(10)}, np.linspace(-5, 13, 400), overlap=1.5, colors=[BASE] * 10, bw=.45, lw=0.7); a.axvspan(-5, 0, color=WRONG, alpha=0.10, lw=0, zorder=0)
a.set(xticks=[-4, 0, 4, 8, 12], xlabel="Log-probability margin"); note(a, "Wrong", (-2.5, 1), (0, -5), "#8E2A24", ha="center", coords=("data", "axes fraction"))

# ---------------------------------------------------------------- (c) where the errors go
s = H; b = F.plot(F.W - s - 5, TOP, s, H, frame="none"); tag(b, "c", f"The {int((m <= 0).sum())} errors"); E = C * (1 - np.eye(10, dtype=int)); heat(b, np.where(E > 0, E, np.nan), list(range(10)), list(range(10)), cmap="Reds", vmin=-1, vmax=8, fmt="{:.0f}", gap=0)
for v in np.arange(-.5, 10): b.axhline(v, color="#E3E6EA", lw=0.5, zorder=0); b.axvline(v, color="#E3E6EA", lw=0.5, zorder=0)
for i in range(10): b.add_patch(mpl.patches.Rectangle((i - .5, i - .5), 1, 1, fc="#EDEFF2", ec="none", zorder=.5))
b.set(xlabel="Predicted", ylabel="True class", xlim=(-.5, 9.5), ylim=(9.5, -.5)); F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
print("errors by true class", E.sum(1).tolist(), "| errors with an eight or a nine:", E[8:].sum() + E[:8, 8:].sum(), "of", E.sum())
