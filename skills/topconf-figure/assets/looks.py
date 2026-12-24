"""The same small diagram and the same plot in all five looks, side by side: writes looks.png.

The curves are made-up shapes that only show the styling.
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "scripts"))
from topconf import *
from PIL import Image

W, H, GAP, DPI = 92, 164, 6, 300
x = np.linspace(0, 1, 60); shapes = {"Ours": 1 - np.exp(-5.5 * x), "PPO": 0.82 * (1 - np.exp(-4 * x)), "DPO": 0.62 * (1 - np.exp(-3 * x))}


def cell(look):
    f = Fig("icml", W / 72, height=H, look=look); f.text(2, 8, look, 8, INK, ha="left", weight="bold", mono=True)
    a, b = f.box(2, 20, 26, 18, "Image", "gray"), f.box(2, 48, 26, 18, "Text", "gray"); g = f.box(52, 29, 38, 28, "Fusion", "blue", sub="$h_\\theta(x)$"); f.merge([a, b], g)
    ax = f.plot(16, 81, W - 19, 60); st = styles(list(shapes), ours="Ours")
    for k, y in shapes.items(): ax.plot(x, y, **dict(st[k], marker="none")); ax.plot(x[12::15], y[12::15], ls="none", **{q: v for q, v in st[k].items() if q in ("color", "marker", "zorder")}, ms=3)
    ax.set(xlim=(0, 1), ylim=(0, 1.08), xticks=[0, .5, 1], yticks=[0, .5, 1], xticklabels=["0", "0.5", "1"], yticklabels=["0", "", "1"], xlabel="Steps $t$", ylabel="Score"); ax.yaxis.labelpad = 0
    return f


ims = []
for look in LOOKS:
    f = cell(look); p = OUT / f"_{look}.png"; f.fig.savefig(p, dpi=DPI); ims.append(Image.open(p).convert("RGB")); ims[-1].load(); p.unlink(); plt.close(f.fig)
g = round(GAP / 72 * DPI); S = Image.new("RGB", (sum(i.width for i in ims) + g * (len(ims) - 1), ims[0].height), "white"); u = 0
for i in ims: S.paste(i, (u, 0)); u += i.width + g
S.save(OUT / "looks.png"); print(S.size)
