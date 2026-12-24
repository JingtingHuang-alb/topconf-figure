"""ICRA, one column (3.40 in), black and white: a control block diagram above its frequency and time response.

Claim: the observer removes a constant load error and pays for it with slightly more gain above 20 rad/s.
Data: data.npz, written by make_data.py (linear simulation of one joint).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = np.load(OUT / "data.npz"); F = Fig("icra", "col", height=230, look="mono"); K, G = "#000000", "#8C8C8C"

# ---------------------------------------------------------------- (a) block diagram: forward path on one line, observer below it, feedback at the bottom
F.tag("a", "Joint loop with disturbance observer", 4, 13); y, yq, yb = 42, 91, 112; R = 4.2
S1, S2, S3, S4 = (F.op(x, q, "", r=R) for x, q in ((24, y), (84, y), (142, y), (113, yq)))
C, P = F.box(40, y - 9, 28, 18, "$C(s)$"), F.box(158, y - 9, 30, 18, "$P(s)$"); Q, V = F.box(98, 61, 30, 16, "$Q(s)$"), F.box(149, yq - 8, 39, 16, "$QP_n^{-1}$")
F.link(Port(4, y, "r"), S1.l, "$\\theta_d$", label_pos=.35); F.link(S1.r, C.l); F.link(C.r, S2.l); F.link(S2.r, S3.l, "$u$", label_pos=.5); F.link(S3.r, P.l); F.link(P.r, Port(240, y, "l"), "$\\theta$", label_pos=.86)
F.link(Port(142, 20, "b"), S3.t, "$d$", label_pos=.25)                                           # load
F.link(Port(113, y, "b"), Q.t); F.link(Q.b, S4.t); F.link(Port(208, yq, "l"), V.r); F.link(V.l, S4.r)
F.link(S4.l, S2.b, "$\\hat{d}$", via=[(84, yq)], label_pos=.5); F.link(Port(208, y, "b"), S1.b, via=[(208, yb), (24, yb)])
for q in ((113, y), (208, y), (208, yq)): F.dot(*q, 1.3, K)
for x, q, s in ((28.6, y + 8.4, "$-$"), (88.6, y + 8.4, "$-$"), (118, yq - 8.4, "$-$")): F.text(x, q, s, 6.5)
F.rect(93, 56, 105, 48, line=G, lw=0.6, z=1, ls=(0, (3.2, 2))); F.text(194, 62.5, "Observer", 6.5, "#4D4D4D", ha="right")

# ---------------------------------------------------------------- (b) frequency response, (c) load step
top, h = 142, 62; b = F.plot(29, top, 86, h); tag(b, "b", "Load to angle"); w = d["w"]; p, q = 20 * np.log10(d["pd"]), 20 * np.log10(d["dob"])
b.fill_between(w, p, q, where=q > p, color="#BDBDBD", lw=0, zorder=1); b.plot(w, p, color=K, lw=1.0, ls=(0, (3.2, 1.6))); b.plot(w, q, color=K, lw=1.4); mark(b, float(d["g"]), "$g$", color="#4D4D4D")
b.set_xscale("log"); logticks(b, "x", [.1, 1, 10, 100, 1000]); b.set(xlim=(.1, 1000), ylim=(-85, 0), yticks=[-80, -40, 0], xlabel="Frequency (rad/s)", ylabel="Gain (dB)")
note(b, "PD", (.16, -15.6), (0, 6)); note(b, "PD + observer", (.16, -62), (9, -8), size=6.5)
c = F.plot(153, top, 86, h); tag(c, "c", "Step load"); t = d["t"]; c.axvspan(.2, 1.1, color="#ECECEC", lw=0, zorder=0); c.plot(t, np.degrees(d["y_pd"]), color=K, lw=1.0, ls=(0, (3.2, 1.6))); c.plot(t, np.degrees(d["y_dob"]), color=K, lw=1.4)
c.set(xlim=(0, 1.6), ylim=(-3.2, 7.6), xticks=[0, .5, 1, 1.5], yticks=[0, 3, 6], xlabel="Time (s)", ylabel="Error (deg)"); note(c, "0.6 N m load", (.65, 1), (0, -5.5), "#4D4D4D", ha="center", coords=("data", "axes fraction"))
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
