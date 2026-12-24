"""Five tabular reinforcement-learning algorithms on 24 generated mazes, ten runs each: the raw scores behind performance profiles and interquartile means.

Score: exact discounted return of the greedy policy, 0 for the uniformly random policy and 1 for the optimal one. numpy; about two minutes. Writes data.npz.
"""
import pathlib
import numpy as np

N, SLIP, GAM, STEPS, TASKS, RUNS = 8, 0.2, 0.97, 12000, 24, 10
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]; S = N * N


def maze(r):
    """Transition tensor P[s, a, s'], start and goal of a maze with 25% walls whose goal can be reached."""
    while True:
        wall = r.random((N, N)) < .25; free = np.argwhere(~wall); s0, g = free[r.choice(len(free), 2, replace=False)]; seen, todo = {tuple(s0)}, [tuple(s0)]
        while todo:
            c = todo.pop()
            for a, b in MOVES:
                q = (c[0] + a, c[1] + b)
                if 0 <= q[0] < N and 0 <= q[1] < N and not wall[q] and q not in seen: seen.add(q); todo.append(q)
        if tuple(g) in seen and abs(s0 - g).sum() >= 6: break
    P = np.zeros((S, 4, S)); go = lambda i, j, m: (i + m[0], j + m[1]) if 0 <= i + m[0] < N and 0 <= j + m[1] < N and not wall[i + m[0], j + m[1]] else (i, j)
    for i in range(N):
        for j in range(N):
            for a in range(4):
                for d, p in ((0, 1 - SLIP), (1, SLIP / 2), (-1, SLIP / 2)): q = go(i, j, MOVES[(a + d) % 4]); P[i * N + j, a, q[0] * N + q[1]] += p
    return P, s0[0] * N + s0[1], g[0] * N + g[1]


def value(P, g, pi):                                      # return from every state: reward 1 on entering the goal, which ends the episode
    T = np.einsum("sa,sat->st", pi, P); r = T[:, g].copy(); T[:, g] = 0; r[g] = 0; T[g] = 0; return np.linalg.solve(np.eye(S) - GAM * T, r)


def best(P, g):
    V = np.zeros(S)
    for _ in range(400): Q = P[:, :, g] + GAM * (P @ np.where(np.arange(S) == g, 0, V)); V = Q.max(1); V[g] = 0
    return np.eye(4)[Q.argmax(1)]


M = [maze(np.random.default_rng(100 + k)) for k in range(TASKS)]; lo = np.array([value(P, g, np.full((S, 4), .25))[s] for P, s, g in M]); hi = np.array([value(P, g, best(P, g))[s] for P, s, g in M])
CP = np.cumsum(np.array([m[0] for m in M]), -1); st, go = np.array([m[1] for m in M]), np.array([m[2] for m in M]); E = TASKS * RUNS; task = np.repeat(np.arange(TASKS), RUNS); I = np.arange(E)
CHECK = np.unique(np.round(np.geomspace(250, STEPS, 14)).astype(int))


def train(alg, seed=0, alpha=.2, eps=.1, plan=8):
    """All tasks and runs advance together, one array element per run."""
    r = np.random.default_rng([seed, sum(map(ord, alg))]); opt = 1.0 if alg == "Optimistic Q" else 0.0; Q = np.full((E, S, 4), opt); Q2 = Q.copy() if alg == "Double Q" else None; tr = np.zeros((E, S, 4)); s = st[task].copy(); out = []
    log = np.zeros((3, E, STEPS), int); act = lambda q: np.where(r.random(E) < eps * (alg != "Optimistic Q"), r.integers(0, 4, E), (q + 1e-6 * r.random(q.shape)).argmax(1)); a = act(Q[I, s] + (Q2[I, s] if Q2 is not None else 0))
    for t in range(STEPS):
        n = (r.random(E)[:, None] > CP[task, s, a]).sum(1).clip(0, S - 1); done = n == go[task]; rew = done * 1.0; b = act(Q[I, n] + (Q2[I, n] if Q2 is not None else 0))
        if alg == "SARSA": boot = Q[I, n, b]
        elif alg == "Double Q":
            sw = r.random(E) < .5; A, B = np.where(sw[:, None], Q[I, n], Q2[I, n]), np.where(sw[:, None], Q2[I, n], Q[I, n]); boot = B[I, A.argmax(1)]; tg = rew + GAM * ~done * boot
            Q[I[sw], s[sw], a[sw]] += alpha * (tg - Q[I, s, a])[sw]; Q2[I[~sw], s[~sw], a[~sw]] += alpha * (tg - Q2[I, s, a])[~sw]
        else: boot = Q[I, n].max(1)
        if alg != "Double Q": Q[I, s, a] += alpha * (rew + GAM * ~done * boot - Q[I, s, a])
        if alg == "Q + replay":                           # eight past transitions, drawn uniformly, after every step
            log[:, :, t] = s, a, n
            for _ in range(plan): ps, pa, pn = log[:, I, r.integers(0, t + 1, E)]; pd = pn == go[task]; Q[I, ps, pa] += alpha * (pd + GAM * ~pd * Q[I, pn].max(1) - Q[I, ps, pa])
        s = np.where(done, st[task], n); a = np.where(done, act(Q[I, s] + (Q2[I, s] if Q2 is not None else 0)), b)
        if t + 1 in CHECK: q = Q + (Q2 if Q2 is not None else 0) + 1e-9 * r.random(Q.shape); out.append([(value(M[k][0], go[k], np.eye(4)[q[e].argmax(1)])[st[k]] - lo[k]) / (hi[k] - lo[k]) for e, k in enumerate(task)])
    return np.array(out).reshape(len(CHECK), TASKS, RUNS).transpose(0, 2, 1)


ALG = ["Q-learning", "SARSA", "Double Q", "Optimistic Q", "Q + replay"]; R = np.array([train(a) for a in ALG])
iq = lambda v: np.sort(v.ravel())[60:-60].mean(); print("steps", CHECK.tolist())
for a, q in zip(ALG, R): print(f"{a:13s} interquartile mean over training {[round(float(iq(v)), 2) for v in q]}; at the end: mean {q[-1].mean():.3f}, median {np.median(q[-1]):.3f}, runs below 0.05: {np.mean(q[-1] < .05) * 100:.0f}%")
np.savez_compressed(pathlib.Path(__file__).with_name("data.npz"), algs=ALG, steps=CHECK, scores=R.astype(np.float32))
