"""NeurIPS, text width (5.50 in): three rounds of speculative decoding beside the speedup they give, in the paper's own type.

Claim: a longer draft is not always faster; the best draft length grows with the acceptance rate.
Numbers: closed form, computed below; no data file. The words in (a) and how many of them are accepted are made up to show the mechanism.
First drawn by the figure-artist sub-agent from a one-page contract; the token cells, the key and the marked maxima now come from the library.
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

# ---------------------------------------------------------------- closed form
C, K, RATES = 0.1, np.arange(21), (0.5, 0.7, 0.9)                        # draft step / target step; draft lengths; acceptance rates
S = {a: (1 - a ** (K + 1)) / ((1 - a) * (1 + C * K)) for a in RATES}      # tokens per round / time per round

# One meaning per colour. Blue: written by the draft model and kept. Orange: written by the target model. Hollow: thrown away. Red: the best draft length, nothing else.
KEPT, OWN = dict(TONES["blue"], mid="#C0D5F3"), dict(TONES["orange"], mid="#EFAE73")      # two steps of grey as well as two hues
LOST = dict(TONES["white"], mid="#FFFFFF", line="#8A93A0", ink=INK)

TOP, BOT = 16, 115
f = Fig("neurips", "full", height=139, look="tex"); (ax0, aw), (bx0, bw) = split(3, f.W - 3, [198, 184], gap=8)

# ---------------------------------------------------------------- (a) three rounds; every length along x is to scale for c = 0.1
ROUNDS = [("the cat sat in", 3, "on"), ("the log by it", 1, "rug"), ("in the air so", 2, "sun")]       # drafts, how many are kept, the target model's own token
k = 4; x0 = ax0 + 25; seg = split(x0, x0 + 168, [C * k, 1] * 3); f.tag("a", f"Three rounds of speculative decoding, $k={k}$", ax0, TOP)
yd, yt, yo, yr = 25, 61.5, 94, 107.5                                      # centre lines: draft model, target model, output, time
last = None
for i, (drafts, n, own) in enumerate(ROUNDS):
    (gx, gw), (tx, tw) = seg[2 * i], seg[2 * i + 1]; w = drafts.split(); tone = [KEPT] * n + [LOST] * (k - n)
    draft = f.tokens(gx, yd - 5.5, [""] * k, size=11, width=gw / k - 0.8, gap=0.8, tone=tone)
    check = f.box(tx, yt - 22, tw, 44, name=f"check {i + 1}"); f.tokens(tx + 2.5, yt - 19.5, w, size=9, width=tw - 5, gap=1, vertical=True, tone=tone, marks=["check"] * n + ["x"] + [None] * (k - n - 1))
    f.tokens(tx, yo - 4.5, w[:n] + [own], size=9, pad=1.05, gap=0.6, tone=[KEPT] * n + [OWN], weight=["normal"] * n + ["bold"])
    f.link(draft.b, check.l, color=MUTED, lw=0.7)
    if last: f.link(last.port("t", 0.8), draft.l, color=MUTED, lw=0.7)
    last = check
f.text(seg[0][0] + seg[0][1] + 3, yd, "$k$ draft\ntokens", 6.5, ha="left")
for s, y, c in (("Draft\nmodel", yd, KEPT["ink"]), ("Target\nmodel", yt, OWN["ink"]), ("Output", yo, INK), ("Time", yr, INK)): f.text(x0 - 5, y, s, 7, c, ha="right")
end = sum(seg[-1]); f.link(Port(x0, yr, "r"), Port(end + 11, yr, "l"), lw=0.7)
for x in [q[0] for q in seg] + [end]: f.line([(x, yr - 2), (x, yr + 2)], INK, 0.6)
for i, (x, w) in enumerate(seg): f.text(x + w / 2, yr + 8, "$ck$" if i % 2 == 0 else "1 target step" if i == 1 else "1", 6.5)
f.key([("box", "Accepted", KEPT, "check"), ("box", "Rejected", LOST, "x"), ("box", "Corrected token", OWN)], x0, 128.3, at=[seg[j][0] for j in (0, 2, 4)])

# ---------------------------------------------------------------- (b) speedup against draft length
b = f.plot(bx0 + 20, TOP, bw - 20.3, BOT - TOP); tag(b, "b", "Speedup over no draft"); b.set(xlim=(-0.5, 20.5), ylim=(0, 4))
b.axhline(1, color=MUTED, lw=0.7, ls=(0, (3.2, 2)), zorder=1.5); note(b, "No draft", (7, 1), (0, -6), MUTED, ha="center"); best = {}
for a, c, (s, up) in zip(RATES, shades("blue", 3), (("$a=0.5$", -8), ("$a=0.7$", 9), ("Acceptance rate $a=0.9$", -8))):
    b.plot(K, S[a], "-o", color=c, lw=1.2, ms=2.2, zorder=3); best[a] = peak(b, K, S[a]); note(b, s, (20, S[a][20]), (0, up), KEPT["ink"], ha="right")
note(b, "Best draft length", best[0.9], (0, 8.5), f.accent, ha="center")
b.set(xticks=sorted({0, 15, 20, *(q[0] for q in best.values())}), yticks=range(5), xlabel="Draft length $k$", ylabel="Speedup $S(k)$")
b.xaxis.set_major_formatter("{x:g}")
for q, z in zip(b.get_xticks(), b.get_xticklabels()):
    if q in [p[0] for p in best.values()]: z.set_color(f.accent); z.set_fontweight("bold")

f.save(OUT / "fig.pdf", preview=OUT / "fig.png")
print("best length and speedup:", {a: (int(q), round(s, 3)) for a, (q, s) in best.items()}, "| at k = 10 with a = 0.5:", round(S[0.5][10], 4))
