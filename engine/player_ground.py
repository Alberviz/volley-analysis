import json
import sys

import cv2
import numpy as np


def ground_from_ref_px(cam, u, v):
    K, rvec, tvec = np.array(cam["K"]), np.array(cam["rvec"]), np.array(cam["tvec"])
    R, _ = cv2.Rodrigues(rvec)
    Hg = K @ np.column_stack([R[:, 0], R[:, 1], tvec])
    w = np.linalg.inv(Hg) @ np.array([u, v, 1.0])
    return w[0] / w[2], w[1] / w[2]


def main(win_path, reg_path, cam_path, t0, t1):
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
        ank = kp[[15, 16]]
        ank = ank[ank[:, 2] > 0.3]
        if len(ank) == 0:
            continue
        u, v = ank[:, 0].mean(), ank[:, 1].max()
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
        q = H @ np.array([u, v, 1.0])
        X, Y = ground_from_ref_px(cam, q[0] / q[2], q[1] / q[2])
        hip = kp[[11, 12]]
        head = kp[0]
        rows.append({"t": fr["t"], "X": round(X, 2), "Y": round(Y, 2), "hip_y": round(float(hip[:, 1].mean()), 1), "ank_y": round(float(v), 1), "head_y": round(float(head[1]), 1), "wrist_y": round(float(kp[[9, 10], 1].min()), 1), "red": p["red"]})
    for r in rows[::3]:
        print(r)
    json.dump(rows, open("player_track.json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
