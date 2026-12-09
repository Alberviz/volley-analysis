import json
import os
import sys

import cv2
import numpy as np

from video_io import frames

ORB_N = 5000
MIN_INL = 120


def person_mask(shape, boxes):
    m = np.full(shape[:2], 255, np.uint8)
    for x0, y0, x1, y1 in boxes:
        cv2.rectangle(m, (int(x0) - 10, int(y0) - 10), (int(x1) + 10, int(y1) + 10), 0, -1)
    m[:140, :520] = 0
    return m


def match(bf, d, d2, k, k2):
    if d is None or d2 is None:
        return None, 0
    ms = [p[0] for p in bf.knnMatch(d, d2, k=2) if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
    if len(ms) < 12:
        return None, 0
    src = np.float32([k[m.queryIdx].pt for m in ms])
    dst = np.float32([k2[m.trainIdx].pt for m in ms])
    H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
    return H, int(mask.sum()) if mask is not None else 0


def main(video, scan_path, ref_png, out_path, fps=5):
    fps = float(fps)
    boxes = {}
    with open(scan_path) as fh:
        for line in fh:
            r = json.loads(line)
            if abs(r["t"] * fps - round(r["t"] * fps)) < 1e-3:
                boxes[r["t"]] = [p["b"] for p in r["people"]]
    done = set()
    if os.path.exists(out_path):
        with open(out_path) as fh:
            done = {json.loads(l)["t"] for l in fh}
    orb = cv2.ORB_create(ORB_N)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    ref = cv2.imread(ref_png, cv2.IMREAD_GRAYSCALE)
    kr, dr = orb.detectAndCompute(ref, None)
    times = sorted(t for t in boxes if t not in done)
    out = open(out_path, "a")
    prev = None
    for t, fr in (frames(video, times[0], times[-1] + 0.01, fps) if times else []):
        if t not in boxes or t in done:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        k, d = orb.detectAndCompute(g, person_mask(g.shape, boxes[t]))
        H, inl = match(bf, d, dr, k, kr)
        src = "ref"
        if (H is None or inl < MIN_INL) and prev is not None and prev[2] is not None:
            Hp, inl2 = match(bf, d, prev[1], k, prev[0])
            if Hp is not None and inl2 >= MIN_INL:
                H, inl, src = prev[2] @ Hp, inl2, "chain"
        if H is not None and inl < 40:
            H = None
        prev = (k, d, H)
        out.write(json.dumps({"t": t, "H": None if H is None else np.round(H, 8).tolist(), "inl": inl, "src": src}) + "\n")
        out.flush()
    out.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
