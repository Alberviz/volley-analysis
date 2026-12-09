import json
import sys

import cv2
import numpy as np

from video_io import frames

ORB_N = 6000
MIN_INL = 120


def person_mask(shape, boxes):
    m = np.full(shape[:2], 255, np.uint8)
    for x0, y0, x1, y1 in boxes:
        cv2.rectangle(m, (int(x0) - 10, int(y0) - 10), (int(x1) + 10, int(y1) + 10), 0, -1)
    m[:140, :470] = 0
    return m


def nearest_boxes(det, t):
    fr = min(det["frames"], key=lambda f: abs(f["t"] - t))
    return [d["b"] for d in fr["d"] if d["c"] == 0 and d["s"] > 0.25]


def main(video, det_path, ref_png, t0, t1, out_path):
    det = json.load(open(det_path))
    orb = cv2.ORB_create(ORB_N)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    ref = cv2.imread(ref_png, cv2.IMREAD_GRAYSCALE)
    kr, dr = orb.detectAndCompute(ref, None)
    out = []
    prev = None
    for t, fr in frames(video, float(t0), float(t1), 60.0):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        k, d = orb.detectAndCompute(g, person_mask(g.shape, nearest_boxes(det, t)))
        H, inl = None, 0
        if d is not None:
            ms = [m for m, n in bf.knnMatch(d, dr, k=2) if m.distance < 0.75 * n.distance]
            if len(ms) >= 12:
                src = np.float32([k[m.queryIdx].pt for m in ms])
                dst = np.float32([kr[m.trainIdx].pt for m in ms])
                H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
                inl = int(mask.sum()) if mask is not None else 0
        if (H is None or inl < MIN_INL) and prev is not None:
            pk, pd, pH = prev
            ms = [m for m, n in bf.knnMatch(d, pd, k=2) if m.distance < 0.75 * n.distance]
            src = np.float32([k[m.queryIdx].pt for m in ms])
            dst = np.float32([pk[m.trainIdx].pt for m in ms])
            Hp, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
            H = pH @ Hp
            inl = -int(mask.sum())
        prev = (k, d, H)
        out.append({"t": t, "H": H.tolist(), "inliers": inl})
    json.dump(out, open(out_path, "w"))
    print(len(out), "min inliers", min(o["inliers"] for o in out))


if __name__ == "__main__":
    main(*sys.argv[1:])
