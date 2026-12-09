import json
import sys

import cv2
import numpy as np

TORSO_FRAC = 0.30
HAND_FRAC = 0.108


def main(win_path, reg_path, cam_path, gx, gy, height_m, t0, t1, out_path):
    win = json.load(open(win_path))
    reg = json.load(open(reg_path))
    cam = json.load(open(cam_path))
    K, rvec, tvec = np.array(cam["K"]), np.array(cam["rvec"]), np.array(cam["tvec"])
    g, _ = cv2.projectPoints(np.array([[float(gx), float(gy), 0.0]]), rvec, tvec, K, None)
    gu, gv = g.ravel()
    ts = np.array([r["t"] for r in reg])
    torso_m = TORSO_FRAC * float(height_m)
    rows = []
    torsos = []
    for fr in win["frames"]:
        if not (float(t0) <= fr["t"] <= float(t1)) or not fr["people"]:
            continue
        p = max(fr["people"], key=lambda q: q["red"])
        kp = np.array(p["kp"])
        if p["red"] < 0.15 or (kp[[5, 6, 11, 12], 2] < 0.3).any():
            continue
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
        ref = cv2.perspectiveTransform(kp[None, :, :2].astype(np.float64), H)[0]
        torsos.append(np.linalg.norm(ref[[5, 6]].mean(0) - ref[[11, 12]].mean(0)))
    s_fixed = torso_m / float(np.median(torsos))
    for fr in win["frames"]:
        if not (float(t0) <= fr["t"] <= float(t1)) or not fr["people"]:
            continue
        p = max(fr["people"], key=lambda q: q["red"])
        if p["red"] < 0.15:
            continue
        kp = np.array(p["kp"])
        if (kp[[5, 6, 11, 12, 15, 16], 2] < 0.3).any():
            continue
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
        ref = cv2.perspectiveTransform(kp[None, :, :2].astype(np.float64), H)[0]
        torso_px = np.linalg.norm(ref[[5, 6]].mean(0) - ref[[11, 12]].mean(0))
        s = s_fixed
        ank = gv - ref[[15, 16], 1].mean()
        k = int(np.argmin(ref[[9, 10], 1]))
        wrist, elbow = ref[9 + k], ref[7 + k]
        fore = wrist - elbow
        tip = wrist + fore / max(np.linalg.norm(fore), 1e-6) * (HAND_FRAC * float(height_m) / s)
        wr = gv - wrist[1]
        tp = gv - tip[1]
        rows.append({"t": fr["t"], "ankle_m": round(float(ank * s), 2), "hand_m": round(float(wr * s), 2), "tip_m": round(float(tp * s), 2), "torso_px": round(float(torso_px), 1)})
    base = np.median([r["ankle_m"] for r in rows[:8]])
    for r in rows:
        r["jump_m"] = round(r["ankle_m"] - float(base), 2)
    peak = max(rows, key=lambda r: r["jump_m"])
    reach = max(rows, key=lambda r: r["hand_m"])
    tips = sorted(r["tip_m"] for r in rows if abs(r["t"] - reach["t"]) <= 0.05)
    tip = tips[len(tips) // 2]
    jumps = sorted(r["jump_m"] for r in rows if abs(r["t"] - peak["t"]) <= 0.05)
    peak["jump_m"] = jumps[len(jumps) // 2]
    json.dump({"rows": rows, "jump_m": peak["jump_m"], "jump_t": peak["t"], "reach_m": reach["hand_m"], "tip_m": tip, "reach_t": reach["t"]}, open(out_path, "w"))
    for r in rows[::3]:
        print(r)
    print("salto", peak["jump_m"], "en", peak["t"], "muñeca", reach["hand_m"], "yemas", tip, "en", reach["t"])


if __name__ == "__main__":
    main(*sys.argv[1:])
