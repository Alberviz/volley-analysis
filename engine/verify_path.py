import json
import sys

import cv2

from video_io import frame_at


def main(video, demo_path, t, out_path):
    D = json.load(open(demo_path))
    fr = frame_at(video, float(t)).copy()
    pts = [p for p in D["path"] if p["t"] <= float(t)]
    for a, b in zip(pts, pts[1:]):
        cv2.line(fr, (int(a["x"]), int(a["y"])), (int(b["x"]), int(b["y"])), (74, 216, 255), 4)
    for p in D["raw"]:
        if p["t"] <= float(t):
            cv2.circle(fr, (int(p["x"]), int(p["y"])), 5, (255, 255, 255), 1)
    cv2.imwrite(out_path, cv2.resize(fr, (1280, 720)))


if __name__ == "__main__":
    main(*sys.argv[1:])
