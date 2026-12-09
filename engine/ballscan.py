import json
import os
import sys

from ultralytics import YOLO

from video_io import frames


def main(video, windows_path, out_path, conf=0.05, batch=16):
    windows = json.load(open(windows_path))
    done = set()
    if os.path.exists(out_path):
        with open(out_path) as fh:
            for line in fh:
                done.add(json.loads(line)["w"])
    model = YOLO("yolo11m.pt")
    out = open(out_path, "a")
    for wi, w in enumerate(windows):
        if wi in done:
            continue
        rows, buf, tb = [], [], []

        def flush():
            res = model.predict(buf, imgsz=1280, classes=[32], conf=float(conf), device=0, verbose=False, half=True)
            for t, r in zip(tb, res):
                rows.append([t, [[round(v, 1) for v in b] + [round(s, 3)] for b, s in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]])
            buf.clear()
            tb.clear()

        for t, fr in frames(video, w["t0"], w["t1"] + 1e-3, 60.0):
            buf.append(fr)
            tb.append(t)
            if len(buf) == int(batch):
                flush()
        if buf:
            flush()
        out.write(json.dumps({"w": wi, "t0": w["t0"], "t1": w["t1"], "frames": rows}, separators=(",", ":")) + "\n")
        out.flush()
    out.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
