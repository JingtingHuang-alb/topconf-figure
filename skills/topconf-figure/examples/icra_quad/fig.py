"""ICRA, full width (7.00 in): one flight as overlaid exposures, with speed and tracking error below it, position for position.

Claim: the vehicle threads four gates in 4.3 s and stays within 7 cm of its path.
Data: course.png, drones.png and data.npz, written by make_data.py (a Skydio X2 model in MuJoCo).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *
from matplotlib.collections import LineCollection

d = np.load(OUT / "data.npz"); WP, HP = map(int, d["size"]); F = Fig("icra", "full", height=214); s = F.W / WP; cut, low = 108, 890; ph = (low - cut) * s; P = lambda q: np.c_[q[:, 0] * s, (q[:, 1] - cut) * s]
CM = mpl.colors.LinearSegmentedColormap.from_list("v", ["#A9CBEA", "#3F7FC1", "#173763"]); NORM = mpl.colors.Normalize(1.8, 3.8); GATE = "#A8430A"; t, v, e, q = d["t"], d["speed"], 100 * d["err"], P(d["path_px"])


def speed_line(ax, x, y, keep, lw, z):                    # one colour scale for the path and for the speed curve, which is its key
    p = np.c_[x, y]; k = slice(None, None, 6); p, c, keep = p[k], v[k], keep[k]; S = np.stack([p[:-1], p[1:]], 1)[keep[:-1] & keep[1:]]
    ax.add_collection(LineCollection(S, colors=CM(NORM(c[:-1][keep[:-1] & keep[1:]])), linewidths=lw, zorder=z, capstyle="round"))


# ---------------------------------------------------------------- course, then the path, then the vehicle on top of it
F.image(plt.imread(OUT / "course.png")[cut:low], 0, 0, F.W, ph, r=0, border=None, z=1, name="course", backdrop=True); speed_line(F.ax, q[:, 0], q[:, 1], d["seen"], 1.7, 2)
F.image(plt.imread(OUT / "drones.png")[cut:low], 0, 0, F.W, ph, r=0, border=None, z=3, name="drones", backdrop=True); F.ax.set_xlim(0, F.W); F.ax.set_ylim(F.H, 0)
xs = q[:, 0]; at = lambda u: np.interp(u, t, xs); y1, h = ph + 5, 23; y2 = y1 + h + 8
for k, u in enumerate(d["gate_t"]): F.text(at(u) + (-2, 2, 2, 4)[k], (31, 8.8, 33.6, 15.4)[k], f"Gate {k + 1}", 6.5, GATE); F.line([(at(u), ph + 1), (at(u), y2 + h)], "#B9BEC6", 0.6, style="dashed", z=1, check=False)

# ---------------------------------------------------------------- speed and error at the same horizontal position as the vehicle above
for y, c, top, ticks, name in ((y1, None, 4.6, [0, 4], "Speed (m/s)"), (y2, INK, 7.2, [0, 6], "Error (cm)")):
    a = F.plot(xs[0], y, xs[-1] - xs[0], h); a.set(xlim=(xs[0], xs[-1]), ylim=(0, top), yticks=ticks, xticks=[]); a.yaxis.tick_right(); a.spines["left"].set_visible(False); a.spines["right"].set_visible(True)
    if c is None: speed_line(a, xs, v, np.ones(len(t), bool), 1.7, 3)
    else: a.plot(xs, e, color=c, lw=1.0)
    F.text(xs[0] - 4, y + h / 2, name.replace(" ", "\n"), 6.5, ha="right"); a.set_xticks([at(k) for k in range(5)]); a.set_xticklabels([f"{k} s" for k in range(5)] if y == y2 else [])
F.save(OUT / "fig.pdf", preview=OUT / "fig.png"); print(f"time {t[-1]:.2f} s, speed {v.min():.1f} to {v.max():.1f} m/s, error up to {e.max():.1f} cm")
