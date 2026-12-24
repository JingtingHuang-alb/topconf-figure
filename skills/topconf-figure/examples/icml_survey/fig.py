"""ICML, both columns (6.75 in): three data panels, one colour, marker and dash per venue throughout.

Claim: what Figure 1 shows sets robotics apart; small text and split typefaces are common to all three venues.
Data: figure1_kind.csv (what Figure 1 is, one count per paper) and figure_text.csv (one row per figure), both from a random sample of accepted papers.
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
import pandas as pd
from topconf import *

kind, txt = pd.read_csv(OUT / "figure1_kind.csv", index_col="venue"), pd.read_csv(OUT / "figure_text.csv")
V = ["ICML", "NeurIPS", "ICRA"]
COL = dict(zip(V, [SERIES[0], TONES["purple"]["line"], OURS]))                   # red: the venue that stands apart
MK, LS = dict(zip(V, "os^")), dict(zip(V, [(0, (1.2, 1.2)), (0, (4, 1.6)), "-"]))
HAIR = dict(color=TONES["gray"]["mid"], lw=0.5)                                    # ICML: no text on grey, so hairlines instead of grey stripes


def wilson(k, n, z=1.96):
    """Share in per cent with its 95% Wilson interval, for one figure per paper."""
    p = k / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * p, 100 * max(0, c - h), 100 * (c + h)


def boot(flag, paper, B=4000, seed=7):
    """Share in per cent with a 95% interval; several figures come from one paper, so papers are resampled."""
    g = pd.DataFrame(dict(z=np.asarray(flag, float), p=np.asarray(paper))).groupby("p").z.agg(["sum", "count"]).to_numpy(float)
    s = g[np.random.default_rng(seed).integers(0, len(g), (B, len(g)))].sum(axis=1); r = s[:, 0] / s[:, 1]
    return 100 * g[:, 0].sum() / g[:, 1].sum(), *(100 * np.quantile(r, [.025, .975]))


def rows(ax, table, short=()):
    """One row per item, the three venues side by side in it. table: {item: {venue: (share, low, high)}}. short: rules that stop early, to leave room for the key."""
    for i, item in enumerate(table):
        if i: ax.axhline(i - .5, xmax=.62 if i in short else 1, zorder=0, **HAIR)
        for j, v in enumerate(V):
            p, lo, hi = table[item][v]; y = i + (j - 1) * .27
            ax.plot([lo, hi], [y, y], color=COL[v], lw=0.8, zorder=3, solid_capstyle="butt"); ax.plot(p, y, MK[v], ms=3.4, color=COL[v], mec="white", mew=0.4, zorder=4, clip_on=False)
    ax.set(ylim=(len(table) - .5, -.5), yticks=range(len(table)), yticklabels=list(table)); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)


fig, (a, b, c) = panels("icml", "full", height=128, ncols=3, gridspec_kw=dict(width_ratios=[1.32, 1.18, 1]))

# (a) one Figure 1 per paper
NAMES = dict(plot="Results plot", method="Method", mixed="Diagram and data", qual="Sample outputs", concept="Concept or task", photo="Photo or render")
T = {NAMES[k]: {v: wilson(kind.loc[v, k], kind.loc[v].sum()) for v in V} for k in NAMES}
rows(a, T, short=[3]); tag(a, "a", "What Figure 1 shows"); a.set(xlim=(0, 62), xticks=[0, 20, 40, 60], xlabel="Share of papers (%)")
for j, v in enumerate(V):                                                          # key in the empty corner; it serves all three panels
    y = 1.86 + .64 * j; a.plot([41.5, 45.5], [y, y], color=COL[v], lw=0.8); a.plot(43.5, y, MK[v], ms=3.4, color=COL[v], mec="white", mew=0.4); note(a, v, (47.4, y), color=COL[v], size=6.5)

# (b) cumulative share of figures by their median text size
b.axvline(6, color=MUTED, lw=0.7, ls=(0, (1, 1.5)), zorder=1); tag(b, "b", "Text size inside figures")
for v in V:
    s = np.sort(txt.median_text_pt[txt.venue == v]); y = 100 * np.arange(1, len(s) + 1) / len(s)
    b.plot(s, y, color=COL[v], ls=LS[v], lw=1.2, zorder=3); b.plot(6, 100 * np.mean(s < 6), MK[v], ms=3.8, color=COL[v], mec="white", mew=0.4, zorder=5)
b.set(xlim=(3, 10), ylim=(0, 100), xticks=[3, 4, 5, 6, 7, 8, 9, 10], yticks=[0, 25, 50, 75, 100], xlabel="Median text size in a figure (pt)", ylabel="Figures at or below (%)")
order = sorted(V, key=lambda v: -np.mean(txt.median_text_pt[txt.venue == v] < 6))
note(b, "Below 6 pt", (9.9, 41), ha="right", color=MUTED, size=6.5)
for i, v in enumerate(order):
    yy = 31 - 10.5 * i; b.plot([6.62, 7.32], [yy, yy], color=COL[v], ls=LS[v], lw=1.2); b.plot(6.97, yy, MK[v], ms=3.4, color=COL[v], mec="white", mew=0.4)
    note(b, v, (7.5, yy), color=COL[v], size=6.5); note(b, f"{100 * np.mean(txt.median_text_pt[txt.venue == v] < 6):.0f}%", (9.9, yy), ha="right", color=COL[v], size=6.5)

# (c) typeface that sets more than 80% of the characters
sel = {"Mostly sans": txt.share_sans > .8, "Mostly serif": txt.share_serif > .8, "Mixed": (txt.share_sans <= .8) & (txt.share_serif <= .8)}
S = {k: {v: boot(m[txt.venue == v], txt.paper[txt.venue == v]) for v in V} for k, m in sel.items()}
rows(c, S); tag(c, "c", "Typeface inside figures"); c.set(xlim=(0, 62), xticks=[0, 20, 40, 60], xlabel="Share of figures (%)")

finish(fig, OUT / "fig.pdf", "icml", "full", preview=OUT / "fig.png")
