import json
import sys

import cv2
import numpy as np

G = np.array([0.0, 0.0, 9.81])


def main(cam_path, fit_path, reg_path, demo_path):
    cam = json.load(open(cam_path))
    K, rvec, tvec = np.array(cam["K"]), np.array(cam["rvec"]), np.array(cam["tvec"])
    F = json.load(open(fit_path))
    reg = json.load(open(reg_path))
    p0, v0, t0 = np.array(F["p0"]), np.array(F["v0"]), F["t0"]
    ts = np.arange(t0, F["t_contact"] + 1e-6, 1 / 60)
    tau = ts - t0
    P = p0[None] + v0[None] * tau[:, None] + 0.5 * G[None] * tau[:, None] ** 2
    pr, _ = cv2.projectPoints(P, rvec, tvec, K, None)
    pr = pr.reshape(-1, 2)
    frames = []
    for r in reg:
        Hi = np.linalg.inv(np.array(r["H"]))
        q = cv2.perspectiveTransform(pr[None].astype(np.float64), Hi)[0]
        frames.append({"t": r["t"], "pts": [[round(float(a), 1), round(float(b), 1)] for a, b in q]})
    D = json.load(open(demo_path))
    D["arc_t"] = [round(float(t), 4) for t in ts]
    D["arc_frames"] = frames
    D["apex_i"] = int(np.argmin(P[:, 2]))
    json.dump(D, open(demo_path, "w"))
    print(len(frames), len(ts))


if __name__ == "__main__":
    main(*sys.argv[1:])
