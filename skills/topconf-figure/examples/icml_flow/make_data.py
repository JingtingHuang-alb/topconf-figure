"""Flow matching between a Gaussian and a three-mode mixture in one dimension, in closed form (no network is trained).

Independent coupling: the marginal velocity is E[x1 - x0 | x_t]. Optimal-transport coupling: x1 = F1^-1(F0(x0)).
Writes data.npz: densities p_t(x), particle paths, sample pairs, and the W2 error of Euler sampling against the number of steps. numpy and scipy; seconds.
"""
import pathlib
import numpy as np
from scipy.stats import norm

W, M, S = np.array([.35, .40, .25]), np.array([-2.3, .35, 2.5]), np.array([.34, .24, .42])
x = np.linspace(-4.2, 4.2, 281); t = np.linspace(0, 1, 81)
q = (np.arange(4000) + .5) / 4000; x0 = norm.ppf(q); grid = np.linspace(-6, 7, 200001); F1 = (W * norm.cdf((grid[:, None] - M) / S)).sum(1); x1 = np.interp(q, F1, grid)      # quantiles of source and target


def u(x, t):                                              # marginal velocity under the independent coupling
    v = (1 - t) ** 2 + t ** 2 * S ** 2; d = x[:, None] - t * M; r = W * np.exp(-.5 * d ** 2 / v) / np.sqrt(v); r /= r.sum(1, keepdims=True)
    return (r * (M + (t * S ** 2 - (1 - t)) / v * d)).sum(1)


def euler(n, x=x0):
    x = x.copy()
    for k in range(n): x = x + u(x, k / n) / n
    return x


P_ind = np.array([(W * norm.pdf(x[:, None], a * M, np.sqrt((1 - a) ** 2 + a ** 2 * S ** 2))).sum(1) for a in t])
P_ot = []
for a in t:                                               # density of (1 - t) x0 + t T(x0) from its quantiles
    z = (1 - a) * x0 + a * x1; P_ot.append(np.interp(x, .5 * (z[1:] + z[:-1]), np.diff(q) / np.diff(z), left=0, right=0))
sel = norm.ppf((np.arange(23) + .5) / 23); paths = [sel.copy()]; X = sel.copy(); n = 1600
for k in range(n):                                        # Heun's method for the drawn paths
    a, b = k / n, (k + 1) / n; k1 = u(X, a); X = X + (k1 + u(X + k1 / n, b)) / 2 / n
    if (k + 1) % 10 == 0: paths.append(X.copy())
ot = np.interp(norm.cdf(sel), F1, grid); rng = np.random.default_rng(4); c = rng.choice(3, 34, p=W); pairs = np.c_[rng.standard_normal(34), M[c] + S[c] * rng.standard_normal(34)]
N = np.array([1, 2, 4, 8, 16, 32, 64, 128]); w2 = [float(np.sqrt(np.mean((np.sort(euler(k)) - x1) ** 2))) for k in N]; one = float(np.sqrt(np.mean((x0 + (x1 - x0) - x1) ** 2)))
P = np.array(paths); L = np.abs(np.diff(P, axis=0)).sum(0) / np.maximum(np.abs(P[-1] - P[0]), 1e-9); bend = np.abs(P - (P[0] + np.linspace(0, 1, len(P))[:, None] * (P[-1] - P[0]))).max(0)
print("W2 of Euler sampling, independent coupling:", dict(zip(N.tolist(), np.round(w2, 4).tolist())), "| optimal transport, one step:", one); print(f"largest departure of a path from a straight line: {bend.max():.2f} (median {np.median(bend):.2f})")
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), x=x.astype(np.float32), t=t.astype(np.float32), P_ind=P_ind.astype(np.float16), P_ot=np.array(P_ot, np.float16), paths=P.astype(np.float16), sel=sel, ot=ot, pairs=pairs, N=N, w2=w2)
