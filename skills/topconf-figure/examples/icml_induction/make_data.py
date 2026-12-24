"""A two-layer attention-only transformer learns to continue repeated random tokens; the copying head of its second layer appears within about a hundred steps.

Each sequence: a random string of 8 to 20 tokens, the same string again, then fresh random tokens. One head per layer; positions enter queries and keys only; the loss is taken on the second copy.
Needs jax. Writes data.npz: loss and head scores for five seeds, and the attention maps of one sequence at three moments. About two minutes on two cores.
"""
import pathlib, sys
import numpy as np
import jax, jax.numpy as jnp

V, D, T, B, STEPS, EVERY, LR = 32, 64, 40, 64, int(sys.argv[1]) if len(sys.argv) > 1 else 800, 10, 2e-3; SEEDS = int(sys.argv[2]) if len(sys.argv) > 2 else 5; tm = jax.tree_util.tree_map


def init(key):
    k = jax.random.split(key, 12); n = lambda i, s, z=.1: jax.random.normal(k[i], s) * z
    return dict(E=n(0, (V, D), .25), P=n(1, (T, D)), U=n(2, (D, V), .02), H=[dict(q=n(3 + 4 * l, (D, D)), k=n(4 + 4 * l, (D, D)), v=n(5 + 4 * l, (D, D)), o=n(6 + 4 * l, (D, D))) for l in range(2)])


def forward(p, x):
    n = x.shape[1]; h = p["E"][x]; mask = jnp.tril(jnp.ones((n, n))) == 0; A = []
    for w in p["H"]: u = h + p["P"][:n]; a = jax.nn.softmax(jnp.where(mask, -1e9, (u @ w["q"]) @ jnp.swapaxes(u @ w["k"], 1, 2) / np.sqrt(D)), -1); A.append(a); h = h + a @ (h @ w["v"]) @ w["o"]
    return h @ p["U"], A


def batch(key, n):
    a, b = jax.random.split(key); s = jax.random.randint(a, (n, T), 0, V); L = jax.random.randint(b, (n, 1), 8, 21); i = jnp.arange(T)[None]; return jnp.take_along_axis(s, jnp.where((i >= L) & (i < 2 * L), i - L, i), 1), L


def parts(p, x, L):
    z, A = forward(p, x); i = jnp.arange(T - 1)[None]; return -jnp.take_along_axis(jax.nn.log_softmax(z[:, :-1]), x[:, 1:, None], 2)[..., 0], ((i >= L) & (i < 2 * L - 1)).astype(jnp.float32), A


def loss(p, x, L): ce, r, _ = parts(p, x, L); return (ce * r).sum() / r.sum()


@jax.jit
def run(s, keys):
    def f(s, k):
        p, m, v, n = s; g = jax.grad(loss)(p, *batch(k, B)); n = n + 1; m = tm(lambda a, b: .9 * a + .1 * b, m, g); v = tm(lambda a, b: .99 * a + .01 * b * b, v, g)
        return (tm(lambda q, a, b: q - LR * (a / (1 - .9 ** n)) / (jnp.sqrt(b / (1 - .99 ** n)) + 1e-8), p, m, v), m, v, n), None
    return jax.lax.scan(f, s, keys)[0]


@jax.jit
def score(p, key):                                        # loss on the second copy; attention one token back in layer 1; attention to the token after the earlier copy in layer 2
    x, L = batch(key, 256); ce, r, A = parts(p, x, L); i = jnp.arange(1, T - 1); j = jnp.maximum(jnp.arange(T - 1)[None] - L + 1, 0)
    return (ce * r).sum() / r.sum(), A[0][:, i, i - 1].mean(), ((jnp.take_along_axis(A[1][:, :-1], j[..., None], 2)[..., 0]) * r).sum() / r.sum()


REC, demo = [], np.random.default_rng(5).permutation(V)[:10]; seq = jnp.array(np.tile(demo, 2)[None])
for seed in range(SEEDS):
    p = init(jax.random.PRNGKey(seed)); z = tm(jnp.zeros_like, p); s = (p, z, z, 0.0); rec, snaps = [], []
    for e in range(STEPS // EVERY + 1):
        rec.append([float(q) for q in score(s[0], jax.random.PRNGKey(10 ** 6 + seed))]); snaps.append([np.asarray(a[0], np.float32) for a in forward(s[0], seq)[1]]) if seed == 0 else None
        if e < STEPS // EVERY: s = run(s, jax.random.split(jax.random.fold_in(jax.random.PRNGKey(seed), e + 1), EVERY))
    r = np.array(rec); REC.append(r); at = lambda c, f: int(EVERY * np.argmax(r[:, c] > f)) if (r[:, c] > f).any() else None
    print(f"seed {seed}: copy loss {r[0, 0]:.2f} -> {r[-1, 0]:.3f}; layer 1 looks one back above 0.5 from step {at(1, .5)}, ends at {r[-1, 1]:.2f}; layer 2 copies above 0.1 / 0.5 / 0.8 from {at(2, .1)} / {at(2, .5)} / {at(2, .8)}, ends at {r[-1, 2]:.2f}", flush=True)
    if seed == 0: maps = np.array(snaps); print("  loss every 200 steps", np.round(r[::10, 0], 2).tolist(), "\n  layer 1", np.round(r[::10, 1], 2).tolist(), "\n  layer 2", np.round(r[::10, 2], 2).tolist(), flush=True)
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), rec=np.array(REC, np.float32), every=EVERY, vocab=V, seq=np.asarray(seq[0]), maps=maps.astype(np.float16))
