import json
import sys

import cv2
import numpy as np
from scipy.optimize import least_squares

G = np.array([0.0, 0.0, 9.81])


def load_cam(path):
    c = json.load(open(path))
    return np.array(c["K"]), np.array(c["rvec"]), np.array(c["tvec"])


def ball_points_ref(ball_path, reg_path, t0, t1, tracks):
    trs = json.load(open(ball_path))
    reg = json.load(open(reg_path))
    ts = np.array([r["t"] for r in reg])
    out = []
    for k in tracks:
        for p in trs[k]["pts"]:
            if t0 <= p["t"] <= t1:
                H = np.array(reg[int(np.abs(ts - p["t"]).argmin())]["H"])
                v = H @ np.array([p["x"], p["y"], 1.0])
                out.append((p["t"], v[0] / v[2], v[1] / v[2]))
    return np.array(sorted(out))


def pos(params, tau):
    p0, v0 = params[:3], params[3:6]
    return p0[None] + v0[None] * tau[:, None] + 0.5 * G[None] * tau[:, None] ** 2


def fit(obs, K, rvec, tvec, t_ref, anchor=None):
    tau = obs[:, 0] - t_ref

    def res(x):
        P = pos(x, tau)
        pr, _ = cv2.projectPoints(P, rvec, tvec, K, None)
        r = (pr.reshape(-1, 2) - obs[:, 1:]).ravel()
        if anchor is not None:
            t_a, y_a, w = anchor
            ya = pos(x, np.array([t_a - t_ref]))[0, 1]
            r = np.append(r, (ya - y_a) * w)
        return r

    best = None
    for y0 in (-2.0, 0.0, 1.0, 2.0, 4.0):
        for z0 in (-2.5, -3.5):
            x0 = np.array([4.5, y0, z0, 0.0, 0.0, -5.0])
            r = least_squares(res, x0, loss="soft_l1", f_scale=4.0)
            if best is None or r.cost < best.cost:
                best = r
    return best


def main(cam_path, ball_path, reg_path, t0, t1, t_contact, tracks, out_path, anchor_y=None):
    K, rvec, tvec = load_cam(cam_path)
    t0, t1, t_contact = float(t0), float(t1), float(t_contact)
    obs = ball_points_ref(ball_path, reg_path, t0, t1, [int(k) for k in tracks.split(",")])
    r = fit(obs, K, rvec, tvec, t0, None if anchor_y is None else (t_contact, float(anchor_y), 60.0))
    x = r.x
    rms = float(np.sqrt(np.mean(r.fun[: 2 * len(obs)] ** 2)))
    tt = np.linspace(t0, t_contact, 60)
    P = pos(x, tt - t0)
    apex_i = int(np.argmin(P[:, 2]))
    v0 = x[3:6]
    speed0 = float(np.linalg.norm(v0))
    elev = float(np.degrees(np.arctan2(-v0[2], np.hypot(v0[0], v0[1]))))
    pc = pos(x, np.array([t_contact - t0]))[0]
    vc = v0 + G * (t_contact - t0)
    reg = json.load(open(reg_path))
    ts = np.array([q["t"] for q in reg])
    path_frames = []
    for t in np.arange(t0, t_contact + 1e-6, 1 / 60):
        Pt = pos(x, np.array([t - t0]))
        pr, _ = cv2.projectPoints(Pt, rvec, tvec, K, None)
        H = np.array(reg[int(np.abs(ts - t).argmin())]["H"])
        q = np.linalg.inv(H) @ np.array([pr[0, 0, 0], pr[0, 0, 1], 1.0])
        path_frames.append({"t": round(float(t), 4), "x": round(float(q[0] / q[2]), 1), "y": round(float(q[1] / q[2]), 1)})
    out = {
        "t0": t0, "t_contact": t_contact, "rms_px": round(rms, 2), "n_obs": int(len(obs)),
        "p0": [round(v, 2) for v in x[:3]], "v0": [round(v, 2) for v in v0],
        "speed0_ms": round(speed0, 2), "elev_deg": round(elev, 1),
        "apex_m": round(float(-P[apex_i, 2]), 2), "apex_t": round(float(tt[apex_i]), 3),
        "flight_s": round(t_contact - t0, 3),
        "contact": {"x_m": round(float(pc[0]), 2), "dist_net_m": round(float(pc[1]), 2), "height_m": round(float(-pc[2]), 2), "speed_ms": round(float(np.linalg.norm(vc)), 2)},
        "path": path_frames,
    }
    json.dump(out, open(out_path, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "path"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
