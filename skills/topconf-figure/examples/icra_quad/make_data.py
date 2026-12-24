"""A quadrotor flies a smooth path through four gates in MuJoCo; eleven poses are cut out and laid over one picture of the course.

    python make_data.py PATH_TO/mujoco_menagerie        (needs mujoco and scipy; MUJOCO_GL=egl without a screen; seconds)

Path: periodic quintic spline through the gate centres. Controller: geometric tracking on SE(3) (Lee et al., CDC 2010) with acceleration feed-forward.
Writes data.npz, course.png (gates, floor and all shadows) and drones.png (the poses, transparent elsewhere). Robot model: MuJoCo Menagerie, Skydio X2, Apache-2.0.
"""
import os, pathlib, sys
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, mujoco as mj
from PIL import Image
from scipy.interpolate import make_interp_spline

OUT = pathlib.Path(__file__).resolve().parent; X2 = pathlib.Path(sys.argv[1]).resolve() / "skydio_x2"
P = np.array([[-5.2, -.6, 1.0], [-3.0, .5, 1.5], [-.8, -.7, 2.2], [1.6, .6, 1.4], [3.7, -.4, 2.0], [5.4, .4, 1.3]]); U = 1.45 * np.array([0, .62, 1.18, 1.80, 2.34, 2.95]); sp = make_interp_spline(U, P, k=5, bc_type=([(1, [1.6, .6, .3]), (2, np.zeros(3))], [(1, [1.6, .2, -.2]), (2, np.zeros(3))])); GATES = range(1, 5)
g = "".join(f'<body pos="{p[0]} {p[1]} {p[2]}" euler="0 0 {np.degrees(np.arctan2(*sp(u, 1)[[1, 0]])):.2f}">' + "".join(f'<geom type="box" size="{a}" pos="{b}" material="gate" contype="0" conaffinity="0"/>' for a, b in ((".03 .62 .045", "0 0 .575"), (".03 .62 .045", "0 0 -.575"), (".03 .045 .62", "0 .575 0"), (".03 .045 .62", "0 -.575 0"))) + f'<geom type="cylinder" size=".018 {(p[2] - .62) / 2}" pos="0 0 {-.62 - (p[2] - .62) / 2}" material="pole" contype="0" conaffinity="0"/></body>' for p, u in ((P[i], U[i]) for i in GATES))
XML = f"""<mujoco><include file="x2.xml"/><statistic center="0 0 1" extent="6"/><option timestep="0.002"/>
<visual><global offwidth="3000" offheight="1200" fovy="24"/><headlight ambient=".45 .45 .45" diffuse=".35 .35 .35" specular="0 0 0"/><quality shadowsize="8192" offsamples="8"/><rgba haze="1 1 1 1"/><map shadowclip="1.6" zfar="60"/></visual>
<asset><texture type="skybox" builtin="flat" rgb1="1 1 1" rgb2="1 1 1" width="64" height="64"/><texture name="g" type="2d" builtin="flat" mark="edge" rgb1=".955 .96 .965" markrgb=".87 .885 .90" width="400" height="400"/><material name="g" texture="g" texrepeat="40 40" reflectance="0"/><material name="gate" rgba=".85 .36 .10 1"/><material name="pole" rgba=".62 .66 .70 1"/></asset>
<worldbody><light directional="true" pos="0 0 8" dir=".12 .18 -1" diffuse=".5 .5 .5" specular=".1 .1 .1"/><geom name="floor" type="plane" size="20 20 .1" material="g" contype="0" conaffinity="0"/>{g}</worldbody></mujoco>"""
tmp = X2 / "_topconf_scene.xml"; tmp.write_text(XML)
try: m = mj.MjModel.from_xml_path(str(tmp))
finally: tmp.unlink()
d = mj.MjData(m); b = m.body("x2").id; M = m.body_mass[b]; Ri = np.zeros(9); mj.mju_quat2Mat(Ri, m.body_iquat[b]); Ri = Ri.reshape(3, 3); I = Ri @ np.diag(m.body_inertia[b]) @ Ri.T; E3 = np.array([0, 0, 1.0]); vee = lambda S: np.array([S[2, 1], S[0, 2], S[1, 0]])
A = np.array([np.r_[1, np.cross(m.site(f"thrust{i}").pos - m.body_ipos[b], E3)[:2], m.actuator_gear[i - 1, 5]] for i in range(1, 5)]).T; Ainv = np.linalg.inv(A)


def attitude(a):                                          # rotation whose z axis carries the thrust, nose along +x
    z = a / np.linalg.norm(a); y = np.cross(z, [1, 0, 0]); y /= np.linalg.norm(y); return np.c_[np.cross(y, z), y, z]


R0 = attitude(sp(0, 2) + 9.81 * E3); q = np.zeros(4); mj.mju_mat2Quat(q, R0.ravel()); d.qpos[:3], d.qpos[3:7], d.qvel[:3], d.qvel[3:6] = sp(0), q, sp(0, 1), vee(R0.T @ (attitude(sp(1e-3, 2) + 9.81 * E3) - R0) / 1e-3); mj.mj_forward(m, d); KR, KW = np.array([420, 420, 25.0]), np.array([34, 34, 8.0]); log, poses = [], [];          # little gain in yaw: the rotors have hardly any torque about z
shots = np.linspace(.06, U[-1] - .06, 11); T = U[-1]
while d.time < T:
    t = d.time; R = d.xmat[b].reshape(3, 3); w = d.qvel[3:6].copy(); ex, ev = d.qpos[:3] - sp(t), d.qvel[:3] - sp(t, 1); a = -14 * ex - 6.5 * ev + 9.81 * E3 + sp(t, 2); Rd = attitude(a); h = 1e-3; Rn = attitude(-14 * ex - 6.5 * ev + 9.81 * E3 + sp(min(t + h, T), 2)); wd = vee(Rd.T @ (Rn - Rd) / h)
    eR = .5 * vee(Rd.T @ R - R.T @ Rd); eW = w - R.T @ Rd @ wd; mom = I @ (-KR * eR - KW * eW) + np.cross(w, I @ w); mom[2] = np.clip(mom[2], -.1, .1); d.ctrl[:] = np.clip(Ainv @ np.r_[M * a @ R[:, 2], mom[0], mom[1], mom[2]], 0, 13)
    if len(poses) < len(shots) and t >= shots[len(poses)]: poses.append(d.qpos.copy())
    log.append(np.r_[t, d.qpos[:3], d.qvel[:3], sp(t), d.ctrl]); mj.mj_step(m, d)
L = np.array(log); e = np.linalg.norm(L[:, 1:4] - L[:, 7:10], axis=1); v = np.linalg.norm(L[:, 4:7], axis=1); tilt = max(np.degrees(np.arccos(np.clip(1 - 2 * (p[4] ** 2 + p[5] ** 2), -1, 1))) for p in poses)
print(f"mass {M:.2f} kg; {T:.2f} s, top speed {v.max():.1f} m/s, tracking error rms {100 * np.sqrt(np.mean(e ** 2)):.1f} cm, largest {100 * e.max():.1f} cm; thrust per rotor {L[:, 10:].min():.1f} to {L[:, 10:].max():.1f} N (limit 13); largest tilt in the pictures {tilt:.0f} deg")
print("distance from each gate centre (cm):", [round(100 * float(np.linalg.norm(L[np.argmin(abs(L[:, 0] - U[i])), 1:4] - P[i])), 1) for i in GATES])
WP, HP = 2800, 1000; ren = mj.Renderer(m, HP, WP); cam = mj.MjvCamera(); cam.azimuth, cam.elevation, cam.distance = 90, -13, 10.6; cam.lookat[:] = [.1, 0, 1.38]
hide = d.qpos.copy(); hide[:3] = [0, 0, -50]


def shot(q, seg=False):
    d.qpos[:] = q; mj.mj_forward(m, d); ren.update_scene(d, cam)
    if seg: ren.enable_segmentation_rendering(); s = ren.render()[..., 0].copy(); ren.disable_segmentation_rendering(); return s
    return ren.render().copy()


bg = shot(hide).astype(int); drone = [i for i in range(m.ngeom) if m.geom_bodyid[i] == b]; course, layer = bg.copy(), np.zeros((HP, WP, 4), np.uint8)
for q in poses:
    im, s = shot(q).astype(int), shot(q, True); k = np.isin(s, drone); course = np.where(k[..., None], course, np.minimum(course, im)); layer[k] = np.c_[im[k], np.full(k.sum(), 255)].astype(np.uint8)
fl = shot(hide, True) == m.geom("floor").id; f = course[fl]; course = course.astype(float); course[fl] = 255 * (1 - .5 * (1 - np.clip(f / np.median(f, 0), 0, 1)))      # floor to white, shadows to light grey
Image.fromarray(course.astype(np.uint8)).save(OUT / "course.png"); Image.fromarray(layer).save(OUT / "drones.png"); a, el = np.radians(cam.azimuth), np.radians(cam.elevation)
fw = np.array([np.cos(el) * np.cos(a), np.cos(el) * np.sin(a), np.sin(el)]); ri = np.cross(fw, E3); ri /= np.linalg.norm(ri); up = np.cross(ri, fw); o = cam.lookat - cam.distance * fw; s = HP / 2 / np.tan(np.radians(24) / 2); px = lambda Q: np.c_[WP / 2 + s * ((Q - o) @ ri) / ((Q - o) @ fw), HP / 2 - s * ((Q - o) @ up) / ((Q - o) @ fw)]
shot(hide); ren.enable_depth_rendering(); Z = ren.render().copy(); ren.disable_depth_rendering(); pp = px(L[:, 1:4]); iu, iv = np.clip(pp[:, 0].astype(int), 0, WP - 1), np.clip(pp[:, 1].astype(int), 0, HP - 1); seen = Z[iv, iu] > (L[:, 1:4] - o) @ fw - .03          # False where a gate post hides the path
np.savez_compressed(OUT / "data.npz", seen=seen, t=L[:, 0], speed=v, err=e, thrust=L[:, 10:].astype(np.float32), path_px=px(L[:, 1:4]).astype(np.float32), gates_px=px(P[list(GATES)]), gate_t=U[list(GATES)], shots=shots[: len(poses)], poses_px=px(np.array(poses)[:, :3]), size=(WP, HP))
