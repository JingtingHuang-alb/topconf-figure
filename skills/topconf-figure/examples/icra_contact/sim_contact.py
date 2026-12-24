"""One-axis impedance-controlled tool pushing into a stiff wall. Pure simulation, semi-implicit Euler, 20 us step.

The approach is 300 mm long, so that every controller reaches the commanded speed before contact.
Writes contact_traces.csv (three stiffnesses against time since contact) and contact_sweep.csv (25 stiffnesses).
"""
import numpy as np, csv
M, KE, DE = 1.5, 2.0e4, 40.0                 # tool mass (kg), wall stiffness (N/m), wall damping (N s/m); the wall face is at x = 0
V, X0, DELTA, T = 0.10, -0.300, 0.010, 3.6   # commanded speed (m/s), start (m), commanded depth (m), horizon (s)
DT = 2e-5


def run(Kd, zeta=1.0):
    """Rows of time, position, target, contact force, tool speed."""
    D = 2 * zeta * np.sqrt(Kd * M); n = int(round(T / DT)); x, v = X0, 0.0; out = np.zeros((n, 5))
    for i in range(n):
        t = i * DT; xd = min(X0 + V * t, DELTA); vd = V if X0 + V * t < DELTA else 0.0
        fc = max(0.0, KE * x + DE * v) if x > 0 else 0.0
        out[i] = t, x, xd, fc, v
        v += (Kd * (xd - x) + D * (vd - v) - fc) / M * DT; x += v * DT
    return out


def facts(r):
    """Contact index, impact peak (first maximum after contact), largest force and when it comes, hold force (mean of the last 40 ms)."""
    f = r[:, 3]; i = int(np.argmax(f > 0)); j = i + int(np.argmax(np.diff(f[i:]) <= 0)); m = int(np.argmax(f))
    return dict(i=i, speed=r[i, 4], impact=f[j], t_impact=(j - i) * DT, largest=f[m], t_largest=(m - i) * DT, hold=f[-2000:].mean())


if __name__ == "__main__":
    KS = [200, 800, 3200]; R = {k: run(k) for k in KS}; F = {k: facts(R[k]) for k in KS}
    with open("contact_traces.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow(["ms_since_contact"] + [f"force_N_Kd{k}" for k in KS])
        for q in range(-1000, 26000, 25): w.writerow([f"{q * DT * 1e3:.2f}"] + [f"{R[k][F[k]['i'] + q, 3]:.4f}" for k in KS])
    with open("contact_sweep.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow(["Kd_N_per_m", "speed_at_contact_m_per_s", "impact_peak_N", "ms_to_impact_peak", "largest_force_N", "ms_to_largest_force", "hold_force_N", "hold_theory_N"])
        for k in np.geomspace(100, 6400, 25):
            q = facts(run(k)); w.writerow([f"{k:.2f}", f"{q['speed']:.5f}", f"{q['impact']:.4f}", f"{q['t_impact'] * 1e3:.2f}", f"{q['largest']:.4f}", f"{q['t_largest'] * 1e3:.2f}", f"{q['hold']:.4f}", f"{k * KE / (k + KE) * DELTA:.4f}"])
    for k in KS: print(k, {a: round(float(b), 4) for a, b in F[k].items()})
