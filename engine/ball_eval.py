import json
import sys

from ultralytics import YOLO

import ball_autolabel as A
from geom import Registration
from video_io import frames

BATCH = 16


def detect(model, video, t0, t1, conf, imgsz=1280):
    out, buf = [], []

    def flush():
        for r in model.predict(buf, imgsz=imgsz, conf=conf, device=0, verbose=False, half=True):
            out.append([b + [s] for b, s in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())])
        buf.clear()

    for _, fr in frames(video, t0, t1, 15):
        buf.append(fr)
        if len(buf) == BATCH:
            flush()
    if buf:
        flush()
    return out


def flight_frames(window, Hs):
    stat = A.static_cells(window, Hs)
    return {int(f) for tr in A.link(window, stat, Hs) for f in A.in_flight(tr)[:, 0]}


def main(video, scan_path, regs_path, match_path, weights, first, last, conf=0.2, imgsz=1280):
    model, reg = YOLO(weights), Registration(regs_path)
    scan, people = A.load_scan(scan_path)
    ts = sorted(scan)
    first, last, conf, imgsz = int(first), int(last), float(conf), int(imgsz)
    total = base = mine = 0
    for p in json.load(open(match_path))["points"]:
        if not first <= p["id"] <= last:
            continue
        times = [t for t in ts if p["t0"] <= t <= p["t1"]]
        new = detect(model, video, times[0], times[-1] + 1e-3, conf, imgsz)
        n = min(len(times), len(new))
        times = times[:n]
        Hs = [reg.at(t) for t in times]
        base += len(flight_frames([A.not_shoes(scan[t], people[t]) for t in times], Hs))
        mine += len(flight_frames([A.not_shoes(b, people[t]) for b, t in zip(new, times)], Hs))
        total += n
    print(json.dumps({"frames": total, "coco_flight": round(base / total, 3), "model_flight": round(mine / total, 3)}))


if __name__ == "__main__":
    main(*sys.argv[1:])
