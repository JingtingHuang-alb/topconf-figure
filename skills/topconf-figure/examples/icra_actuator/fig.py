"""ICRA, one column (3.40 in): an exploded view beside the two curves that fix its gear ratio.

Claim: only ratios between 7.4 and 10 give the leg its torque without making the rotor feel heavier than the leg.
Numbers: closed form from the assumed values below (no hardware, no product data).
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

TAU, ETA, J, LEG, NEED = 3.0, 0.90, 6e-5, 6e-3, 20.0                    # motor torque (N m), gear efficiency, rotor inertia and leg inertia (kg m2), joint torque wanted (N m)
lo, hi = NEED / (ETA * TAU), np.sqrt(LEG / J); N = np.linspace(1, 16, 200); print(f"ratio from {lo:.1f} to {hi:.1f}")
F = Fig("icra", "col", height=186); P = iso(47, 160, 1.0); GEAR, FLUX = "yellow", "orange"

# ---------------------------------------------------------------- (a) exploded view, drawn from the bottom up on one axis
F.tag("a", "Joint module", 5, 19); F.line([(47, 20), (47, 183)], "#8A93A0", 0.6, z=2.8, check=False).set_linestyle((0, (6, 1.5, 1, 1.5)))
base = F.disc(P, 0, 0, 0, 29, 6, "gray", hole=5, zo=3.0); stator = F.disc(P, 0, 0, 25, 27, 11, FLUX, hole=18, zo=3.2); rotor = F.disc(P, 0, 0, 56, 16.5, 11, "blue", hole=6, zo=3.4)
ring = F.disc(P, 0, 0, 84, 27, 6, GEAR, hole=21, zo=3.6); F.disc(P, 0, 0, 84, 7, 6, GEAR, teeth=11, zo=3.72)
for k, a in enumerate(np.radians([150, 30, 270])): F.disc(P, 13.4 * np.cos(a), 13.4 * np.sin(a), 84, 7, 6, GEAR, teeth=11, zo=3.7 + 0.02 * k + (0.04 if k else 0))
out = F.disc(P, 0, 0, 112, 20, 5, "green", hole=5, zo=3.9)
for n, s in ((out, "Output flange"), (ring, "Planetary stage\n1 : $N$"), (rotor, "Rotor, inertia $J$"), (stator, "Stator"), (base, "Housing")): F.leader(n.right[0], n.right[1], 91, n.right[1], s, 6.5, color="#3A424D")

# ---------------------------------------------------------------- (b), (c) what the ratio buys and what it costs
x, w, h = 170, 67, 56
b = F.plot(x, 19, w, h); tag(b, "b", "Joint torque"); b.plot(N, ETA * TAU * N, color=TONES["green"]["line"], lw=1.4); b.axhline(NEED, color=INK, lw=0.7, ls=(0, (3, 1.6))); b.set(xlim=(1, 16), ylim=(0, 42), yticks=[0, 20, 40], ylabel="N m"); b.set_xticks([4, 8, 12, 16]); b.set_xticklabels([]); note(b, "Needed", (1.4, NEED), (0, 6)); note(b, f"$N$ from {lo:.1f}\nto {hi:.0f}".split("\n")[0], (10.5, 9.5), (0, 0), TONES["green"]["ink"], size=6); note(b, f"to {hi:.0f}", (10.5, 4), (0, 0), TONES["green"]["ink"], size=6)
c = F.plot(x, 101, w, h); tag(c, "c", "Reflected inertia"); c.plot(N, 1e3 * J * N ** 2, color=TONES["blue"]["line"], lw=1.4); c.axhline(1e3 * LEG, color=INK, lw=0.7, ls=(0, (3, 1.6))); c.set(xlim=(1, 16), ylim=(0, 16), yticks=[0, 6, 12], xticks=[4, 8, 12, 16], xlabel="Gear ratio $N$", ylabel="g m$^2$"); note(c, "Leg", (1.4, 1e3 * LEG), (0, 6))
for a in (b, c): a.axvspan(lo, hi, color="#DCEBE0", lw=0, zorder=0)
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")
