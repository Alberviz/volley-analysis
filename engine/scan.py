import json
import os
import sys

import cv2
import numpy as np
from ultralytics import YOLO

from video_io import frames

COLORS = {
    "red": [((0, 110, 70), (9, 255, 255)), ((168, 110, 70), (180, 255, 255))],
    "navy": [((100, 60, 20), (130, 255, 120))],
    "blue": [((95, 70, 110), (125, 255, 255))],
    "white": [((0, 0, 170), (180, 45, 255))],
    "black": [((0, 0, 0), (180, 255, 60))],
    "yellow": [((18, 90, 120), (35, 255, 255))],
    "grey": [((0, 0, 70), (180, 40, 165))],
}


def color_fracs(hsv):
    if hsv.size == 0:
        return [0.0] * len(COLORS)
    out = []
    for rngs in COLORS.values():
        m = np.zeros(hsv.shape[:2], bool)
        for lo, hi in rngs:
            m |= cv2.inRange(hsv, lo, hi) > 0
        out.append(round(float(m.mean()), 2))
    return out


def region(frame, kp, a, b, widen):
    pa, pb = kp[a], kp[b]
    if min(pa[:, 2].min(), pb[:, 2].min()) < 0.3:
        return np.zeros((0, 0, 3), np.uint8)
    xs = np.r_[pa[:, 0], pb[:, 0]]
    ya, yb = pa[:, 1].mean(), pb[:, 1].mean()
    w = xs.max() - xs.min()
    x0, x1 = int(xs.min() - widen * w), int(xs.max() + widen * w)
    y0, y1 = int(min(ya, yb)), int(max(ya, yb))
    y0, y1 = y0 + (y1 - y0) // 6, y1 - (y1 - y0) // 6
    return frame[max(y0, 0):max(y1, 1), max(x0, 0):max(x1, 1)]


def appearance(frame, kp):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    torso = region(hsv, kp, [5, 6], [11, 12], 0.0)
    knees = kp[[13, 14]]
    hips = kp[[11, 12]]
    shorts = np.zeros((0, 0, 3), np.uint8)
    if min(hips[:, 2].min(), knees[:, 2].min()) >= 0.3:
        mid = hips.copy()
        mid[:, :2] = hips[:, :2] * 0.55 + knees[:, :2] * 0.45
        y0, y1 = int(hips[:, 1].mean()), int(mid[:, 1].mean())
        x0, x1 = int(min(hips[:, 0].min(), mid[:, 0].min())), int(max(hips[:, 0].max(), mid[:, 0].max()))
        shorts = hsv[max(y0, 0):max(y1, 1), max(x0, 0):max(x1, 1)]
    return color_fracs(torso), color_fracs(shorts)


def main(video, t0, t1, out_path, fps=15, batch=8):
    t0, t1, fps, batch = float(t0), float(t1), float(fps), int(batch)
    det = YOLO("yolo11m.pt")
    pose = YOLO("yolo11m-pose.pt")
    if os.path.exists(out_path):
        with open(out_path) as fh:
            for line in fh:
                t0 = max(t0, json.loads(line)["t"] + 0.5 / fps)
    out = open(out_path, "a")
    buf, tbuf = [], []

    def flush():
        rd = det.predict(buf, imgsz=1280, classes=[32], conf=0.08, device=0, verbose=False, half=True)
        rp = pose.predict(buf, imgsz=1280, conf=0.3, device=0, verbose=False, half=True)
        for fr, t, a, p in zip(buf, tbuf, rd, rp):
            balls = [[round(x, 1) for x in b] + [round(s, 2)] for b, s in zip(a.boxes.xyxy.tolist(), a.boxes.conf.tolist())]
            people = []
            if p.keypoints is not None:
                for b, s, kp in zip(p.boxes.xyxy.tolist(), p.boxes.conf.tolist(), p.keypoints.data.cpu().numpy()):
                    tc, sc = appearance(fr, kp)
                    people.append({"b": [round(v, 1) for v in b], "s": round(s, 2), "kp": [[round(float(a), 1), round(float(b_), 1), round(float(c), 2)] for a, b_, c in kp], "torso": tc, "shorts": sc})
            out.write(json.dumps({"t": t, "balls": balls, "people": people}, separators=(",", ":")) + "\n")
        out.flush()
        buf.clear()
        tbuf.clear()

    for t, fr in frames(video, t0, t1, fps):
        buf.append(fr)
        tbuf.append(t)
        if len(buf) == batch:
            flush()
    if buf:
        flush()
    out.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
