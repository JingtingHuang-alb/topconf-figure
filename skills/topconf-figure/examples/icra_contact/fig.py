"""ICRA, full width (7.00 in): sketch on the left, two data panels on the right.

Claim: below about 1 kN/m, a softer impedance target lowers the hold force, not the impact peak.
Data: contact_traces.csv and contact_sweep.csv, written by sim_contact.py (a one-axis simulation, no robot).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
import pandas as pd
from topconf import *

tr, sw = pd.read_csv(OUT / "contact_traces.csv"), pd.read_csv(OUT / "contact_sweep.csv")
KD = [200, 800, 3200]
STOP = 100.0                                         # ms after contact: the target x_d reaches its final depth

# One meaning per colour. Red: the impact peak, the thing to see. Blue: the controller and the hold force it sets. Grey: the rest.
HIT, CTRL, BODY = OURS, TONES["blue"], TONES["gray"]
SHADE = dict(zip(KD, shades("blue", 3)))             # stiffness is ordered, so one hue from light to dark

H, TOP, BOT = 126, 14, 104                           # panel tops and bottoms shared by all three panels
f = Fig("icra", "full", height=H)
(ax0, aw), (bx0, bw), (cx0, cw) = split(3, f.W - 3, [160, 172, 136], gap=14)

# ---------------------------------------------------------------- (a) sketch
f.tag("a", "Impedance-controlled contact", ax0, TOP)
wall, back = ax0 + 97, ax0 + aw - 5; goal = wall + 49; yt, hs = 55, 9     # wall face, fixed end, target; tool axis; half spring-damper distance
f.band(wall, TOP, back - wall, BOT - TOP, tone="gray", r=0)
f.line([(ax0, BOT), (back, BOT)], BODY["line"], 0.6); f.line([(wall, TOP), (wall, BOT)], INK, 0.9, z=3.2)
f.ground(back, TOP, back, BOT, side=-1)
f.arm_to(ax0 + 13, BOT - 8.3, ax0 + 63, yt, links=(58, 36, 8), width=5.5, accent="gray", grip=0)
tool = f.box(ax0 + 63, yt - 4.5, wall - ax0 - 63.4, 9, "Tool", dict(BODY, fill="#FFFFFF"), size=6.5, r=3.4, z=6, corners=(0, 1, 1, 0))
f.box(ax0 + 62, yt - 6.5, 3.4, 13, tone="gray", solid=True, r=0.8, z=6.5, name="flange")
x0, x1 = wall + 7, goal - 7
for p in ([(wall, yt), (x0, yt)], [(x0, yt - hs), (x0, yt + hs)], [(x1, yt - hs), (x1, yt + hs)], [(x1, yt), (goal, yt)]): f.line(p, CTRL["line"], 0.8, z=6)
f.spring(x0, yt - hs, x1, yt - hs, color=CTRL["line"]); f.damper(x0, yt + hs, x1, yt + hs, color=CTRL["line"])
f.line([(goal, yt - hs - 4), (goal, BOT)], CTRL["line"], 0.7, style="dashed", z=3)
mid = (wall + goal) / 2
f.text(mid, TOP + 8, "Wall, $k_e$", 6.5); f.text(mid, yt, "Virtual", 6.5, CTRL["ink"])
f.text(mid, yt - hs - 8, "$K_d$", color=CTRL["ink"]); f.text(mid, yt + hs + 9, "$D_d$", color=CTRL["ink"])
f.dim(wall, BOT - 11, goal, BOT - 11, "10 mm")
f.text(wall, BOT + 9, "$x$"); f.text(goal, BOT + 9, "$x_d$", color=CTRL["ink"])
f.vec(wall - 26, yt - 10, wall - 2, yt - 10, lw=0.9); f.text(wall - 2, yt - 17, "$v$ = 0.10 m/s", 6.5, ha="right")
f.vec(wall - 1, yt + 10, wall - 25, yt + 10, "$F_c$", lw=0.9, side="other")

# ---------------------------------------------------------------- (b) force against time
b = f.plot(bx0 + 21, TOP, bw - 21 - 20, BOT - TOP); tag(b, "b", "Contact force over time")
T0, T1 = -10, 250
phase(b, STOP, T1, "Hold")
for k in KD:
    y = tr[f"force_N_Kd{k}"]; w = tr.ms_since_contact.between(T0, T1); hit = sw.loc[np.isclose(sw.Kd_N_per_m, k)].iloc[0]
    b.plot(tr.ms_since_contact[w], y[w], color=SHADE[k], lw=1.1, zorder=3)
    b.plot(hit.ms_to_impact_peak, hit.impact_peak_N, "o", ms=4, mfc=HIT, mec="white", mew=0.5, zorder=6)
    b.plot(T1, hit.hold_force_N, "s", ms=3, color=CTRL["line"], zorder=6, clip_on=False)
    note(b, str(k), (T1, hit.hold_force_N), (4, 0))
top = tr.force_N_Kd3200.max(); b.plot(STOP, top, "o", ms=3.6, mfc="white", mec=BODY["line"], mew=0.8, zorder=6)
note(b, "$x_d$ stops", (STOP, top), (4.5, 3), MUTED)
note(b, "$K_d$", (T1, 27.6), (4, 17.5), MUTED); note(b, "(N/m)", (T1, 27.6), (4, 8.5), MUTED)
note(b, "Impact", (12, 19.8), (0, 14.4), HIT, "center"); note(b, "peak", (12, 19.8), (0, 7.2), HIT, "center")
b.set(xlim=(T0, T1), ylim=(0, 63), xticks=[0, 50, 100, 150, 200, 250], yticks=[0, 20, 40, 60], xlabel="Time since contact (ms)", ylabel="Contact force $F_c$ (N)")

# ---------------------------------------------------------------- (c) sweep over the target stiffness
c = f.plot(cx0 + 21, TOP, cw - 21, BOT - TOP); tag(c, "c", "Force versus stiffness")
K = sw.Kd_N_per_m; early = sw.ms_to_impact_peak < STOP; late = sw.largest_force_N > sw.impact_peak_N + 1e-6; late |= ~early
c.plot(K, sw.hold_theory_N, color=INK, lw=0.8); c.plot(K, sw.hold_force_N, "s", ms=2.6, color=CTRL["line"], zorder=4)
c.plot(K[late], sw.largest_force_N[late], "-o", color=BODY["line"], lw=0.8, ms=3.2, mfc="white", mew=0.8, zorder=4, clip_on=False)
c.plot(K[early], sw.impact_peak_N[early], "-o", color=HIT, lw=1.7, ms=3.0, zorder=5)
c.set_xscale("log"); logticks(c, "x", [100, 200, 500, 1000, 2000, 5000])
c.set(xlim=(92, 6700), ylim=(0, 63), yticks=[0, 20, 40, 60], xlabel="Target stiffness $K_d$ (N/m)", ylabel="Force (N)")
note(c, "Impact peak", (100, 15.6), (0, 8), HIT); note(c, "Hold force", (100, 1.0), (0, 9.5), CTRL["ink"]); note(c, "When $x_d$ stops", (2150, 36.5), color=MUTED, ha="right")
c.plot([100, 128], [57.5, 57.5], color=INK, lw=0.8); note(c, "Hold force, theory", (128, 57.5), (3, 0)); note(c, r"$K_d k_e/(K_d + k_e)\times$10 mm", (100, 57.5), (0, -9))

f.save(OUT / "fig.pdf", preview=OUT / "fig.png")
