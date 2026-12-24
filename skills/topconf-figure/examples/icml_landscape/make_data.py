"""Full-batch gradient descent on a small network: sharpness climbs to 2 / step size and stays there (edge of stability).

Data: 200 images of scikit-learn's digits set, squared loss on one-hot targets. Network: 64-64-64-10 with tanh, small starting weights. Needs jax and scikit-learn; under a minute on two cores.
Writes data.npz: loss and sharpness for three step sizes, and the loss surface around one stretch of the middle run.
"""
import pathlib
import numpy as np
import jax, jax.numpy as jnp
from jax.flatten_util import ravel_pytree
from sklearn.datasets import load_digits

D = load_digits(); rng = np.random.default_rng(0); i = rng.permutation(len(D.target))[:200]
X = D.images[i].reshape(200, -1) / 16.0; X = jnp.array((X - X.mean(0)) / (X.std() + 1e-9), jnp.float32); Y = jnp.eye(10)[D.target[i]]
SIZES = (64, 64, 64, 10); KEYS = jax.random.split(jax.random.PRNGKey(1), 4)
th0, un = ravel_pytree([(0.5 * jax.random.normal(k, (a, b)) / np.sqrt(a), jnp.zeros(b)) for k, a, b in zip(KEYS, SIZES, SIZES[1:])])


def loss(th):
    h = X
    for j, (W, b) in enumerate(un(th)): h = h @ W + b; h = jnp.tanh(h) if j < 2 else h
    return 0.5 * jnp.mean(jnp.sum((h - Y) ** 2, 1))


g = jax.jit(jax.grad(loss)); hvp = lambda th, v: jax.jvp(jax.grad(loss), (th,), (v,))[1]


@jax.jit
def top(th, v):                                          # largest Hessian eigenvalue by power iteration on H + c I, warm-started
    def f(_, s): w = hvp(th, s) + 3.0 * s; return w / jnp.linalg.norm(w)
    v = jax.lax.fori_loop(0, 60, f, v); return v @ hvp(th, v), v


ETAS, T, EVERY = (2 / 3, 2 / 5, 2 / 8), 3000, 10
step = jax.jit(lambda th, eta: jax.lax.scan(lambda q, _: (q - eta * jax.grad(loss)(q), loss(q)), th, None, length=EVERY))
out = {}
for eta in ETAS:
    th, v, L, S = th0, jax.random.normal(jax.random.PRNGKey(2), th0.shape), [], []
    v = v / jnp.linalg.norm(v); keep = []
    for _ in range(T // EVERY): lam, v = top(th, v); S.append(float(lam)); keep.append(np.asarray(th)); th, l = step(th, eta); L += [float(q) for q in l]
    out[eta] = dict(L=np.array(L), S=np.array(S), keep=keep); print(f"step size 2/{2 / eta:.0f}: sharpness at the end {S[-1]:.1f}, loss {L[-1]:.4f}, crosses 2/eta at step {next((EVERY * j for j, s in enumerate(S) if s > 2 / eta), None)}")

# the surface: top eigenvector against the direction in which the averaged iterate moves
eta = ETAS[1]; j0 = 40; th = jnp.array(out[eta]["keep"][j0]); path = [np.asarray(th)]
for _ in range(60): th = th - eta * g(th); path.append(np.asarray(th))
path = np.array(path); mid = path.mean(0); _, u = top(jnp.array(mid), v); u = np.asarray(u)
drift = path[-10:].mean(0) - path[:10].mean(0); drift -= (drift @ u) * u; w = drift / np.linalg.norm(drift)
A, B = (path - mid) @ w, (path - mid) @ u; ra, rb = np.abs(A).max() * 1.25, np.abs(B).max() * 1.7
ga, gb = np.linspace(-ra, ra, 81), np.linspace(-rb, rb, 81); f = jax.jit(jax.vmap(lambda a, b: loss(jnp.array(mid) + a * w + b * u)))
Z = np.array([f(jnp.array(ga), jnp.full(81, b)) for b in gb]); off = np.linalg.norm(path - mid - np.outer(A, w) - np.outer(B, u), axis=1).max() / np.linalg.norm(path - mid, axis=1).max()
print(f"surface: loss {Z.min():.4f} to {Z.max():.4f}; largest distance of an iterate from the plane, as a share of its distance from the centre: {off:.2f}")
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), etas=ETAS, every=EVERY, loss=np.array([out[e]["L"] for e in ETAS], np.float32), sharp=np.array([out[e]["S"] for e in ETAS], np.float32),
                    ga=ga.astype(np.float32), gb=gb.astype(np.float32), Z=Z.astype(np.float32), A=A.astype(np.float32), B=B.astype(np.float32), start=j0 * EVERY)
