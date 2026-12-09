import json
import sys

import cv2
import numpy as np


def ray_plane_y(cam, u, v, y_plane):
    K, rvec, tvec = np.array(cam["K"]), np.array(cam["rvec"]), np.array(cam["tvec"])
    R, _ = cv2.Rodrigues(rvec)
    C = -R.T @ tvec
    d = R.T @ np.linalg.inv(K) @ np.array([u, v, 1.0])
    s = (y_plane - C[1]) / d[1]
    return C + s * d


def main(win_path, reg_path, cam_path, y_plane, t0, t1, out_path):
    win = json.load(open(win_path))
    reg = json.load(open(reg_path))
    cam = json.load(open(cam_path))
    ts = np.array([r["t"] for r in reg])
    rows = []
    for fr in win["frames"]:
        if not (float(t0) <= fr["t"] <= float(t1)) or not fr["people"]:
            continue
        p = max(fr["people"], key=lambda q: q["red"])
        if p["red"] < 0.15:
            continue
        kp = np.array(p["kp"])
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])

        def z_of(idx):
            pts = kp[idx]
            pts = pts[pts[:, 2] > 0.3]
            if len(pts) == 0:
                return None
            u, v = pts[:, 0].mean(), pts[:, 1].min()
            q = H @ np.array([u, v, 1.0])
            P = ray_plane_y(cam, q[0] / q[2], q[1] / q[2], float(y_plane))
            return float(-P[2]), float(P[0])

        hip, wr, an, hd = z_of([11, 12]), z_of([9, 10]), z_of([15, 16]), z_of([0])
        rows.append({"t": fr["t"], "hip_z": hip and round(hip[0], 2), "hand_z": wr and round(wr[0], 2), "hand_x": wr and round(wr[1], 2), "ankle_z": an and round(an[0], 2), "head_z": hd and round(hd[0], 2)})
    json.dump(rows, open(out_path, "w"))
    for r in rows[::3]:
        print(r)


if __name__ == "__main__":
    main(*sys.argv[1:])
