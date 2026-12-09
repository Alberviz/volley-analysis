import json
import sys

import cv2
import numpy as np

from video_io import frames

SCALE = 0.5
DIFF = 22
AREA = (8, 260)


def main(video, t0, t1, out_path):
    buf = []
    rows = []
    for ft, fr in frames(video, float(t0), float(t1), 60.0):
        g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(fr, None, fx=SCALE, fy=SCALE), cv2.COLOR_BGR2GRAY), (3, 3), 0)
        buf.append((ft, g))
        if len(buf) < 5:
            continue
        buf = buf[-5:]
        t, c = buf[2]
        d = np.minimum(cv2.absdiff(c, buf[0][1]), cv2.absdiff(c, buf[4][1]))
        m = (d > DIFF).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        cands = []
        for k in range(1, n):
            x, y, w, h, a = st[k]
            if AREA[0] <= a <= AREA[1] and 0.5 < w / max(h, 1) < 2.0 and a / (w * h) > 0.45:
                cands.append([round(float(cen[k][0] / SCALE), 1), round(float(cen[k][1] / SCALE), 1), round(float(np.sqrt(a / np.pi) / SCALE), 1)])
        rows.append([round(t, 4), cands])
    json.dump(rows, open(out_path, "w"))
    print(len(rows), sum(len(r[1]) for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
