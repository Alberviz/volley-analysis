import json
import os
import sys

from ultralytics import YOLO

from video_io import frames

LOOK_BACK = 30.0
BATCH = 16


def windows(points):
    prev = 0.0
    for p in points:
        yield max(prev, p["t_score"] - LOOK_BACK), p["t1"]
        prev = p["t_score"]


def main(video, points_path, weights, out_path, conf=0.15, fps=15):
    model = YOLO(weights)
    conf, fps = float(conf), float(fps)
    done = set()
    if os.path.exists(out_path):
        with open(out_path) as fh:
            done = {json.loads(line)["t"] for line in fh}
    out = open(out_path, "a")
    buf, tb = [], []

    def flush():
        for t, r in zip(tb, model.predict(buf, imgsz=1280, conf=conf, device=0, verbose=False, half=True)):
            balls = [[round(v, 1) for v in b] + [round(s, 2)] for b, s in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]
            out.write(json.dumps({"t": t, "balls": balls}) + "\n")
        out.flush()
        buf.clear()
        tb.clear()

    for t0, t1 in windows(json.load(open(points_path))):
        for t, fr in frames(video, t0, t1, fps):
            if t in done:
                continue
            done.add(t)
            buf.append(fr)
            tb.append(t)
            if len(buf) == BATCH:
                flush()
    if buf:
        flush()


if __name__ == "__main__":
    main(*sys.argv[1:])
