import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from fit3d import ball_points_ref
from player_ground import ground_from_ref_px


def to_ref(H, x, y):
    q = H @ np.array([x, y, 1.0])
    return q[0] / q[2], q[1] / q[2]


def defender_ground(win, reg, cam, t_dig, u, v):
    ts = np.array([r["t"] for r in reg])
    fr = min(win["frames"], key=lambda f: abs(f["t"] - t_dig))
    H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
    best = None
    for p in fr["people"]:
        kp = np.array(p["kp"])
        wr = [to_ref(H, *kp[j, :2]) for j in (9, 10) if kp[j, 2] > 0.3]
        ank = kp[[15, 16]]
        ank = ank[ank[:, 2] > 0.3]
        if not wr or not len(ank):
            continue
        d = min(np.hypot(a - u, b - v) for a, b in wr)
        if best is None or d < best[0]:
            best = (d, to_ref(H, ank[:, 0].mean(), ank[:, 1].max()))
    return ground_from_ref_px(cam, *best[1])


def main(cam_path, ball_path, reg_path, win_path, fit_path, tracks, t_from, out_path, dig_h=0.4, arms_ahead=0.3):
    cam = json.load(open(cam_path))
    F = json.load(open(fit_path))
    c = F["contact"]
    C = np.array([c["x_m"], c["dist_net_m"], c["height_m"]])
    tc = F["t_contact"]
    obs = ball_points_ref(ball_path, reg_path, float(t_from), 1e9, [int(k) for k in tracks.split(",")])
    t_dig, u, v = obs[int(np.argmax(obs[:, 2]))]
    gx, gy = defender_ground(json.load(open(win_path)), json.load(open(reg_path)), cam, t_dig, u, v)
    Dg = np.array([gx, gy - float(arms_ahead), float(dig_h)])
    dt = float(t_dig - tc)
    dists = [float(np.linalg.norm(Dg + np.array([0, dy, dh]) - (C + np.array([0, cy, 0])))) for dy in (-0.5, 0.5) for dh in (-0.2, 0.2) for cy in (-0.5, 0.5)]
    dist = float(np.linalg.norm(Dg - C))
    out = {
        "t_contact": round(tc, 3),
        "t_dig": round(float(t_dig), 3),
        "time_s": round(dt, 3),
        "dist_m": round(dist, 2),
        "avg_kmh": round(dist / dt * 3.6),
        "range_kmh": [round(min(dists) / (dt + 0.015) * 3.6), round(max(dists) / (dt - 0.015) * 3.6)],
        "dig": [round(float(x), 2) for x in Dg],
    }
    json.dump(out, open(out_path, "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
