"""Test error of minimum-norm regression on random ReLU features over the plane of samples n and features p.

Target: a linear teacher in 30 dimensions plus a small quadratic part, with noise of variance 0.25. Error: excess mean squared error on 1,000 fresh points, divided by the variance of the signal.
numpy; about two minutes on two cores. Writes data.npz.
"""
import pathlib, sys
import numpy as np

d, SEEDS = 30, int(sys.argv[1]) if len(sys.argv) > 1 else 20
G = np.unique(np.round(np.geomspace(20, 640, 26)).astype(int)); E, TR, R = (np.zeros((SEEDS, len(G), len(G))) for _ in range(3)); LAM = np.geomspace(1e-3, 1e2, 11); var = 1 + 2 * 0.25 ** 2
for s in range(SEEDS):
    r = np.random.default_rng(s); b, Q = (v / np.linalg.norm(v) for v in r.standard_normal((2, d))); W = r.standard_normal((d, G[-1])) / np.sqrt(d); f = lambda X: X @ b + 0.25 * ((X @ Q) ** 2 - 1)
    X, Xt = r.standard_normal((G[-1], d)), r.standard_normal((1000, d)); y, yt = f(X) + 0.5 * r.standard_normal(G[-1]), f(Xt); A, At = np.maximum(X @ W, 0), np.maximum(Xt @ W, 0)
    for j, p in enumerate(G):
        for i, n in enumerate(G):
            B, T, wide = A[:n, :p], At[:, :p], p > n; K = B @ B.T if wide else B.T @ B; w, U = np.linalg.eigh(K); ok = w > w[-1] * 1e-12                      # singular values squared, from the smaller Gram matrix
            c = U.T @ (y[:n] if wide else B.T @ y[:n]); P, Ptr = (T @ (B.T @ U), B @ (B.T @ U)) if wide else (T @ U, B @ U); h = np.where(ok, c / np.where(ok, w, 1), 0)
            E[s, i, j] = np.mean((P @ h - yt) ** 2) / var; TR[s, i, j] = np.mean((Ptr @ h - y[:n]) ** 2) / var; R[s, i, j] = min(np.mean((P @ (c / (np.maximum(w, 0) + l * n)) - yt) ** 2) for l in LAM) / var
m = np.median(E, 0); a = int(np.argmin(np.abs(G - 160))); print("grid:", G.tolist()); print(f"n = {G[a]}: peak at p = {G[np.argmax(m[a])]} with error {m[a].max():.1f}; best below the peak {m[a, :np.argmax(m[a])].min():.3f}; at p = {G[-1]} {m[a, -1]:.3f}; tuned ridge there {np.median(R, 0)[a, -1]:.3f}")
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), G=G, test=E.astype(np.float32), train=TR.astype(np.float32), ridge=R.astype(np.float32))
