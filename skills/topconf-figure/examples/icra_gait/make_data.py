"""A Unitree Go2 trots in MuJoCo; one stride is rendered at four phases, with foot contacts and ground reaction forces.

    python make_data.py PATH_TO/mujoco_menagerie        (needs mujoco; MUJOCO_GL=egl without a screen; half a minute)

Controller, 60 lines: stance feet share the wrench that holds height, attitude and speed; swing feet follow a cycloid to a Raibert foothold.
Writes data.npz and frames/0.png to 3.png. Robot model: MuJoCo Menagerie, Unitree Go2, BSD-3-Clause.
"""
import os, pathlib, sys
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, mujoco as mj
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent; GO2 = pathlib.Path(sys.argv[1]).resolve() / "unitree_go2"
XML = """<mujoco><include file="go2.xml"/><statistic center="0 0 .2" extent="1"/>
<visual><global offwidth="1600" offheight="1200" fovy="22"/><headlight ambient=".42 .42 .42" diffuse=".38 .38 .38" specular="0 0 0"/><quality shadowsize="8192" offsamples="8"/><rgba haze="1 1 1 1"/><map shadowclip="8"/></visual>
<asset><texture type="skybox" builtin="flat" rgb1="1 1 1" rgb2="1 1 1" width="64" height="64"/><texture name="g" type="2d" builtin="flat" mark="edge" rgb1=".95 .955 .96" markrgb=".84 .86 .88" width="400" height="400"/><material name="g" texture="g" texrepeat="100 100" texuniform="false" reflectance="0"/></asset>
<worldbody><light directional="true" pos="0 -1 4" dir=".25 .35 -1" diffuse=".55 .55 .55" specular=".1 .1 .1" castshadow="true"/><geom name="floor" type="plane" size="20 20 .1" material="g" friction=".9"/></worldbody></mujoco>"""
tmp = GO2 / "_topconf_scene.xml"; tmp.write_text(XML)
try: m = mj.MjModel.from_xml_path(str(tmp))
finally: tmp.unlink()
d = mj.MjData(m); mj.mj_resetDataKeyframe(m, d, 0); mj.mj_forward(m, d)
LEG = ["FL", "FR", "RL", "RR"]; foot = [m.geom(n).id for n in LEG]; hip = [m.body(n + "_thigh").id for n in LEG]; base = m.body("base").id; dof = [m.joint(f"{n}_{j}_joint").dofadr[0] for n in LEG for j in ("hip", "thigh", "calf")]
MASS = m.body_subtreemass[base]; W = MASS * 9.81; PER, DUTY, V, HZ, LIFT, SETTLE, LAND = 0.40, 0.60, 0.8, 0.285, 0.065, 0.4, 0.75; PHASE = np.array([0, .5, .5, 0]); r0 = 0.022
skew = lambda a: np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); lift = np.array([d.geom_xpos[f].copy() for f in foot]); was = np.ones(4, bool); xd = 0.0; log = []; land = lift.copy()          # feet land after LAND of the swing time, before they must carry load


def control():
    global xd
    t = d.time; go = t > SETTLE; vd = V * min(1, max(0, (t - SETTLE) / 0.8)); xd += vd * m.opt.timestep; R = d.xmat[base].reshape(3, 3); p, v, w = d.subtree_com[base], d.qvel[:3], R @ d.qvel[3:6]
    ph = ((t - SETTLE) / PER + PHASE) % 1 if go else np.zeros(4); st = ph < DUTY; tau = np.zeros(12); X = np.array([d.geom_xpos[f] for f in foot]); J = []
    for f in foot: j = np.zeros((3, m.nv)); mj.mj_jacGeom(m, d, j, None, f); J.append(j)
    yaw = np.arctan2(R[1, 0], R[0, 0]); e = np.array([-np.arctan2(R[2, 1], R[2, 2]), np.arcsin(np.clip(R[2, 0], -1, 1)), -yaw])
    b = np.r_[MASS * np.array([60 * (xd - d.qpos[0]) + 14 * (vd - v[0]), -60 * d.qpos[1] - 14 * v[1], 260 * (HZ - d.qpos[2]) - 26 * v[2] + 9.81]), 140 * e - 9 * w]
    S = np.where(st)[0]; A = np.vstack([np.hstack([np.eye(3)] * len(S)), np.hstack([skew(X[i] - p) for i in S])]) if len(S) else None
    if len(S):
        Q = np.diag([1, 1, 2, 12, 12, 6.0]); f = np.linalg.solve(A.T @ Q @ A + 2e-3 * np.eye(3 * len(S)), A.T @ Q @ b).reshape(-1, 3); f[:, 2] = np.clip(f[:, 2], 8, 160); k = .6 * f[:, 2]; f[:, 0] = np.clip(f[:, 0], -k, k); f[:, 1] = np.clip(f[:, 1], -k, k)
        for i, q in zip(S, f): tau[3 * i:3 * i + 3] = -J[i][:, dof[3 * i:3 * i + 3]].T @ q
    for i in range(4):
        if st[i]: lift[i] = X[i]; was[i] = True; continue
        s = min(1.0, (ph[i] - DUTY) / (1 - DUTY) / LAND); c = s - np.sin(2 * np.pi * s) / (2 * np.pi); h = d.xpos[hip[i]] + p - d.xpos[hip].mean(0); goal = np.array([h[0] + v[0] * DUTY * PER / 2 + .05 * (v[0] - vd), h[1] + .08 * v[1], r0])      # hip, shifted so that the feet frame the centre of mass
        goal = goal if s < 1 else land[i]; land[i] = goal; want = lift[i] + c * (goal - lift[i]); want[2] = r0 - .002 + LIFT * .5 * (1 - np.cos(2 * np.pi * s)); vw = np.r_[(goal - lift[i])[:2] * (1 - np.cos(2 * np.pi * s)) / ((1 - DUTY) * PER * LAND), LIFT * np.pi * np.sin(2 * np.pi * s) / ((1 - DUTY) * PER * LAND)]
        Ji = J[i][:, dof[3 * i:3 * i + 3]]; tau[3 * i:3 * i + 3] = Ji.T @ (700 * (want - X[i]) + 16 * (vw - J[i] @ d.qvel)) + d.qfrc_bias[dof[3 * i:3 * i + 3]]
    tau += -d.qfrc_passive[dof] + d.qfrc_bias[dof] * np.repeat(st, 3)                            # joint damping and leg weight, fed forward
    d.ctrl[:] = np.clip(tau, m.actuator_ctrlrange[:, 0], m.actuator_ctrlrange[:, 1]); return ph, st


def paper(im, floor):                                     # floor to white, shadows to a light grey: the picture sits on the page without an edge
    im = im.astype(float); q = im[floor]; im[floor] = 255 * (1 - .55 * (1 - np.clip(q / np.median(q, 0), 0, 1))); return im.astype(np.uint8)


def forces():
    F, c = np.zeros((4, 3)), np.zeros(6)
    for k in range(d.ncon):
        g = d.contact[k].geom
        for i, f in enumerate(foot):
            if f in g: mj.mj_contactForce(m, d, k, c); q = d.contact[k].frame.reshape(3, 3).T @ c[:3]; F[i] += q if g[1] == f else -q
    return F


T0 = SETTLE + 8 * PER; END = T0 + PER; shots = T0 + PER * np.array([.08, .33, .58, .83]); (OUT / "frames").mkdir(exist_ok=True); ren = mj.Renderer(m, 760, 1120); cam = mj.MjvCamera(); cam.azimuth, cam.elevation, cam.distance = 90, -9, 2.05; pics = []; k = 0
while d.time < END + PER + .01:
    ph, st = control(); mj.mj_step(m, d); F = forces(); log.append(np.r_[d.time, ph, st, F.ravel(), d.qpos[:7], d.qvel[:3]])
    if k < len(shots) and d.time >= shots[k]:
        cam.lookat[:] = [d.qpos[0], 0, .205]; ren.update_scene(d, cam); im = ren.render().copy(); ren.enable_segmentation_rendering(); fl = ren.render()[..., 0] == m.geom("floor").id; ren.disable_segmentation_rendering(); Image.fromarray(paper(im, fl)).save(OUT / "frames" / f"{k}.png"); a, e = np.radians(cam.azimuth), np.radians(cam.elevation)
        fw = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); ri = np.cross(fw, [0, 0, 1]); ri /= np.linalg.norm(ri); up = np.cross(ri, fw); o = cam.lookat - cam.distance * fw; s = 760 / 2 / np.tan(np.radians(22) / 2)
        px = lambda q: np.array([1120 / 2 + s * ((q - o) @ ri) / ((q - o) @ fw), 760 / 2 - s * ((q - o) @ up) / ((q - o) @ fw)]); pics.append([np.r_[px(d.geom_xpos[f] - [0, 0, r0]), px(d.geom_xpos[f] - [0, 0, r0] + F[i] / 700)] for i, f in enumerate(foot)]); k += 1
L = np.array(log); t = L[:, 0]; w = (t >= T0) & (t <= END); G = L[:, 9:21].reshape(-1, 4, 3); rp = np.degrees([np.arctan2(2 * (q[0] * q[1] + q[2] * q[3]), 1 - 2 * (q[1] ** 2 + q[2] ** 2)) for q in L[w, 24:28]]), np.degrees([np.arcsin(np.clip(2 * (q[0] * q[2] - q[3] * q[1]), -1, 1)) for q in L[w, 24:28]])
print(f"mass {MASS:.1f} kg, weight {W:.0f} N; over the stride: speed {L[w, 28].mean():.2f} m/s, height {L[w, 23].mean() * 100:.1f} cm (range {np.ptp(L[w, 23]) * 1000:.0f} mm), roll {rp[0].min():.1f} to {rp[0].max():.1f} deg, pitch {rp[1].min():.1f} to {rp[1].max():.1f} deg, mean vertical force {G[w, :, 2].sum(1).mean():.0f} N, peak {G[w, :, 2].sum(1).max():.0f} N")
np.savez_compressed(OUT / "data.npz", phase=(t[w] - T0) / PER, plan=L[w, 5:9].astype(bool), F=G[w].astype(np.float32), z=L[w, 23], shots=(shots - T0) / PER, arrows=np.array(pics), size=(1120, 760), weight=W, period=PER)
