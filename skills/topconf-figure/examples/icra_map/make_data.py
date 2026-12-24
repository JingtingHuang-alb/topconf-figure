"""Pose-graph SLAM on a simulated floor: a differential-drive robot laps a corridor, wheel odometry drifts, one loop closure pulls the map together.

Ray-cast lidar (180 beams, 2 cm noise) in a floor plan of line segments; odometry with 2% slip, heading noise and a small constant heading bias that the noise model does not know; Gauss-Newton on SE(2) with odometry and scan-matching edges. numpy; seconds. Writes data.npz.
"""
import pathlib
import numpy as np

r = np.random.default_rng(8); wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
box = lambda x0, y0, x1, y1: [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
SEG = box(0, 0, 24, 14) + box(4, 4, 11, 10) + box(14, 4, 20, 10) + box(6, 0, 6.3, 1.2) + box(17, 12.6, 17.3, 14) + box(0, 8.4, 1.2, 8.7) + box(22.6, 5, 24, 5.3) + box(11.0, 6.6, 11.9, 7.4) + box(9.4, 12.9, 10.6, 14) + box(21.6, 11.6, 22.4, 12.4)
A, B = np.array([s[0] for s in SEG], float), np.array([s[1] for s in SEG], float); BEAM = np.linspace(-np.pi, np.pi, 180, endpoint=False)


def scan(p):
    a = p[2] + BEAM; d = np.c_[np.cos(a), np.sin(a)]; e = B - A; den = d[:, None, 0] * e[None, :, 1] - d[:, None, 1] * e[None, :, 0]; o = A - p[:2]
    with np.errstate(divide="ignore", invalid="ignore"): t = (o[None, :, 0] * e[None, :, 1] - o[None, :, 1] * e[None, :, 0]) / den; k = (o[None, :, 0] * d[:, None, 1] - o[None, :, 1] * d[:, None, 0]) / den
    t = np.where((t > 0) & (k >= 0) & (k <= 1), t, np.inf).min(1); return np.where(t < 7.5, t + 0.02 * r.standard_normal(len(a)), np.nan)


W = np.array([(2, 2), (12.5, 2), (22, 2.2), (22, 7.5), (20.8, 11.2), (12.5, 11.7), (2.2, 11.8), (2, 6), (2.2, 2.4), (6, 2.2)]); fine = np.concatenate([np.linspace(a, b, 60, endpoint=False) for a, b in zip(W, W[1:])]); ker = np.hanning(41); ker /= ker.sum()
pad = np.pad(fine, ((20, 20), (0, 0)), "edge"); sm = np.c_[np.convolve(pad[:, 0], ker, "valid"), np.convolve(pad[:, 1], ker, "valid")]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(sm, axis=0).T))]; g = np.arange(0, s[-1], .45); xy = np.c_[np.interp(g, s, sm[:, 0]), np.interp(g, s, sm[:, 1])]
h = np.unwrap(np.arctan2(*np.gradient(xy, axis=0).T[::-1])); G = np.c_[xy, h]; n = len(G)
rel = lambda a, b: np.r_[np.array([[np.cos(a[2]), np.sin(a[2])], [-np.sin(a[2]), np.cos(a[2])]]) @ (b[:2] - a[:2]), wrap(b[2] - a[2])]; comp = lambda a, d: np.r_[a[:2] + np.array([[np.cos(a[2]), -np.sin(a[2])], [np.sin(a[2]), np.cos(a[2])]]) @ d[:2], a[2] + d[2]]
SO = np.array([.03, .015, .014]); Z = [(i, i + 1, rel(G[i], G[i + 1]) * np.r_[1.02, 1, 1] + SO * r.standard_normal(3) + np.r_[0, 0, .0030], SO) for i in range(n - 1)]; O = [G[0]]
for z in Z: O.append(comp(O[-1], z[2]))
O = np.array(O); SL = np.array([.03, .03, .008]); LC = [(i, j) for j in range(n - 1, n - 9, -2) for i in [int(np.argmin(np.hypot(*(G[: n // 3, :2] - G[j, :2]).T)))] if np.hypot(*(G[i, :2] - G[j, :2])) < 1.2]; Z += [(i, j, rel(G[i], G[j]) + SL * r.standard_normal(3), SL) for i, j in LC]


def solve(X, Z, it=15):
    X = X.copy(); hist = []
    for _ in range(it):
        H = np.zeros((3 * n, 3 * n)); b = np.zeros(3 * n); c = 0
        for i, j, z, sg in Z:
            a, q = X[i], X[j]; R = np.array([[np.cos(a[2]), np.sin(a[2])], [-np.sin(a[2]), np.cos(a[2])]]); d = q[:2] - a[:2]; e = np.r_[R @ d - z[:2], wrap(q[2] - a[2] - z[2])]; dR = np.array([[-np.sin(a[2]), np.cos(a[2])], [-np.cos(a[2]), -np.sin(a[2])]])
            Ji = np.zeros((3, 3)); Ji[:2, :2] = -R; Ji[:2, 2] = dR @ d; Ji[2, 2] = -1; Jj = np.zeros((3, 3)); Jj[:2, :2] = R; Jj[2, 2] = 1; W = np.diag(1 / sg ** 2); I, K = slice(3 * i, 3 * i + 3), slice(3 * j, 3 * j + 3)
            H[I, I] += Ji.T @ W @ Ji; H[I, K] += Ji.T @ W @ Jj; H[K, I] += Jj.T @ W @ Ji; H[K, K] += Jj.T @ W @ Jj; b[I] += Ji.T @ W @ e; b[K] += Jj.T @ W @ e; c += e @ W @ e
        H[:3, :3] += 1e8 * np.eye(3); X -= np.linalg.solve(H, b).reshape(n, 3); hist.append(c)
    C = np.linalg.inv(H); return X, np.array([C[3 * i: 3 * i + 2, 3 * i: 3 * i + 2] for i in range(n)]), hist


_, CO, _ = solve(O, Z[: n - 1], 2); X, CX, hist = solve(O, Z); S = [scan(p) for p in G]
cloud = lambda P: np.concatenate([(p[:2] + np.nan_to_num(q)[:, None] * np.c_[np.cos(p[2] + BEAM), np.sin(p[2] + BEAM)])[np.isfinite(q)] for p, q in list(zip(P, S))[::2]])
eo, ex = (np.hypot(*(P[:, :2] - G[:, :2]).T) for P in (O, X)); print(f"{n} poses over {g[-1]:.0f} m, {len(LC)} loop closures; position error odometry: end {eo[-1]:.2f} m, rms {np.sqrt(np.mean(eo ** 2)):.2f} m; after optimisation: end {ex[-1]:.2f} m, rms {np.sqrt(np.mean(ex ** 2)):.2f} m; cost {hist[0]:.0f} -> {hist[-1]:.1f}")
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), seg=np.c_[A, B], truth=G, odo=O, opt=X, cov_odo=CO, cov_opt=CX, loops=np.array(LC), cloud_odo=cloud(O).astype(np.float32), cloud_opt=cloud(X).astype(np.float32), dist=g, err_odo=eo, err_opt=ex)
