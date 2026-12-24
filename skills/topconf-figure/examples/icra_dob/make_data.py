"""Disturbance observer on a torque-controlled joint: frequency response from disturbance to position, and the answer to a load step.

Plant 1 / (J s^2 + b s) with J 20% above its nominal value; PD controller; second-order low-pass filter Q with bandwidth 30 rad/s. Linear simulation by zero-order hold at 1 kHz. numpy and scipy; seconds. Writes data.npz.
"""
import pathlib
import numpy as np
from scipy.signal import cont2discrete

J, b, Jn, bn, Kp, Kd, g = 0.012, 0.05, 0.010, 0.05, 6.0, 0.35, 30.0
w = np.logspace(-1, 3, 400); s = 1j * w; P, Pn, C = 1 / (J * s ** 2 + b * s), 1 / (Jn * s ** 2 + bn * s), Kp + Kd * s; Q = g ** 2 / (s ** 2 + 1.414 * g * s + g ** 2)
pd = P / (1 + P * C); dob = P * (1 - Q) / (1 - Q + Q * P / Pn + P * C)                       # d -> y without and with the observer
# states: q, dq, z1, z2 (filter Q on the control), r1, r2 (filter Q s^2 Jn + Q s bn on the position)
F = np.array([[0, 1], [-g ** 2, -1.414 * g]]); n = 6; dt, T = 1e-3, 1.6; t = np.arange(int(T / dt)) * dt; d = np.where((t >= .2) & (t < 1.1), 0.6, 0.0); out = {}
for name, on in (("pd", 0), ("dob", 1)):
    A, Bd = np.zeros((n, n)), np.zeros((n, 1)); u = np.zeros(n); q = np.eye(n)
    zd = lambda i: g ** 2 * q[2 + i]                                                            # output of Q on u and on y
    d2y = g ** 2 * (-g ** 2 * q[4] - 1.414 * g * q[5] + q[0]); dy = g ** 2 * q[5]                 # Q s^2 y, Q s y
    dhat = Jn * d2y + bn * dy - g ** 2 * q[2]; u = -Kp * q[0] - Kd * q[1] - on * dhat
    A[0] = q[1]; A[1] = (u - b * q[1]) / J; A[2:4, 2:4] = F; A[3] += u; A[4:6, 4:6] = F; A[5] += q[0]; Bd[1, 0] = 1 / J
    Ad, B, *_ = cont2discrete((A, Bd, np.eye(n), np.zeros((n, 1))), dt); x = np.zeros(n); y, h = [], []
    for k in range(len(t)): y.append(x[0]); h.append(dhat @ x); x = Ad @ x + B[:, 0] * d[k]
    out[name] = np.array(y); out[name + "_hat"] = np.array(h); print(f"{name}: largest real part of a pole {np.linalg.eigvals(A).real.max():.2f}, peak error {np.degrees(np.abs(y).max()):.2f} deg, error just before the load leaves {np.degrees(y[1098]):.2f} deg")
k = np.argmin(abs(w - 1)); print("attenuation at 1 rad/s (dB): PD", round(20 * np.log10(abs(pd[k])), 1), "with observer", round(20 * np.log10(abs(dob[k])), 1)); c = np.where(abs(dob) > abs(pd))[0]; print("observer worse than PD from", round(w[c[0]], 1), "to", round(w[c[-1]], 1), "rad/s; largest loss (dB)", round(float((20 * np.log10(abs(dob) / abs(pd))).max()), 1))
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), w=w, pd=abs(pd), dob=abs(dob), t=t, d=d, y_pd=out["pd"], y_dob=out["dob"], d_hat=out["dob_hat"], g=g)
