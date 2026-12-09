import json
import sys

import cv2
import numpy as np

from video_io import frame_at


def main(video, ball_path, t0, t1, fps_out, out_path, cols=6, w=480):
    trs = json.load(open(ball_path))
    tiles = []
    t = t0
    while t <= t1:
        fr = frame_at(video, t).copy()
        for k, tr in enumerate(trs):
            pts = [p for p in tr["pts"] if t - 0.6 <= p["t"] <= t + 0.02]
            for a, b in zip(pts, pts[1:]):
                cv2.line(fr, (int(a["x"]), int(a["y"])), (int(b["x"]), int(b["y"])), (0, 230, 255), 3)
            if pts:
                p = pts[-1]
                cv2.circle(fr, (int(p["x"]), int(p["y"])), 14, (0, 230, 255), 3)
                cv2.putText(fr, str(k), (int(p["x"]) + 16, int(p["y"])), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 230, 255), 3)
        cv2.putText(fr, f"{t:.2f}", (20, 1060), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 4)
        tiles.append(cv2.resize(fr, (w, int(w * 9 / 16))))
        t += 1 / fps_out
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(out_path, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], float(a[3]), float(a[4]), float(a[5]), a[6])
