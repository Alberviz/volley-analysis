import json
import sys

import cv2
import numpy as np


def ray_plane_y(K, R, t, u, v, y0):
    C = -R.T @ t
    d = R.T @ np.linalg.inv(K) @ np.array([u, v, 1.0])
    s = (y0 - C[1]) / d[1]
    return C + s * d


def main(win_path, reg_path, cam_path, t0, t1, hand_frac, height_m, plane_y, standing_reach, out_path):
    win = json.load(open(win_path))
    reg = json.load(open(reg_path))
    cam = json.load(open(cam_path))
    K = np.array(cam["K"])
    R, _ = cv2.Rodrigues(np.array(cam["rvec"], dtype=float))
    t = np.array(cam["tvec"], dtype=float).reshape(3)
    ts = np.array([r["t"] for r in reg])
    rows = []
    for fr in win["frames"]:
        if not (float(t0) <= fr["t"] <= float(t1)) or not fr["people"]:
            continue
        p = max(fr["people"], key=lambda q: q["red"])
        kp = np.array(p["kp"])
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
        ref = cv2.perspectiveTransform(kp[None, :, :2].astype(np.float64), H)[0]
        k = int(np.argmin(ref[[9, 10], 1]))
        wr, el = ref[9 + k], ref[7 + k]
        W = ray_plane_y(K, R, t, wr[0], wr[1], float(plane_y))
        E = ray_plane_y(K, R, t, el[0], el[1], float(plane_y))
        fore = W - E
        tip = W + fore / np.linalg.norm(fore) * float(hand_frac) * float(height_m)
        rows.append({"t": fr["t"], "wrist_m": round(float(-W[2]), 3), "tip_m": round(float(-tip[2]), 3)})
    tips = np.array([r["tip_m"] for r in rows])
    smooth = np.array([np.median(tips[max(0, i - 2):i + 3]) for i in range(len(tips))])
    i = int(smooth.argmax())
    reach = float(smooth[i])
    res = {"rows": rows, "reach_m": round(reach, 2), "reach_t": rows[i]["t"], "jump_m": round(reach - float(standing_reach), 2)}
    json.dump(res, open(out_path, "w"))
    print("alcance", res["reach_m"], "en", res["reach_t"], "salto", res["jump_m"])


if __name__ == "__main__":
    main(*sys.argv[1:])
