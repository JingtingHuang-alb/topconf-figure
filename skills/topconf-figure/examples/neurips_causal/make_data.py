"""Three estimates of a causal effect when the common cause is not measured: regression, front-door adjustment, and the back-door estimate that would need the hidden variable.

Linear model: U -> X, U -> Y, X -> M -> Y, unit-variance Gaussian noise; the true effect of X on Y is 0.5 (0.8 x 0.625). 600 data sets per sample size. numpy; seconds. Writes data.npz.
"""
import pathlib
import numpy as np

A, B, UX, UY, REPS = 0.8, 0.625, 1.0, 0.9, 600; N = np.array([30, 50, 100, 200, 400, 800, 1600, 3200]); out = np.zeros((3, len(N), REPS)); r = np.random.default_rng(0)
ols = lambda y, *c: np.linalg.lstsq(np.column_stack([np.ones(len(y)), *c]), y, rcond=None)[0][1]
for i, n in enumerate(N):
    for k in range(REPS):
        u, e1, e2, e3 = r.standard_normal((4, n)); x = UX * u + e1; m = A * x + e2; y = B * m + UY * u + e3; out[:, i, k] = ols(y, x), ols(m, x) * ols(y, m, x), ols(y, x, u)
print("true effect", A * B)
for nm, o in zip(("regression", "front door", "back door"), out): print(f"{nm:11s}", {int(n): f"{v.mean():.3f} [{np.quantile(v, .025):.2f}, {np.quantile(v, .975):.2f}]" for n, v in zip(N, o)})
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), N=N, est=out.astype(np.float32), truth=A * B)
