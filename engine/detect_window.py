import json
import sys

import cv2
import numpy as np
from ultralytics import YOLO

from video_io import frames as read_frames


def red_fraction(frame, box):
    x0, y0, x1, y1 = [int(v) for v in box]
    h = y1 - y0
    crop = frame[max(y0 + int(0.18 * h), 0):max(y0 + int(0.5 * h), 1), max(x0, 0):max(x1, 1)]
    if crop.size == 0:
        return 0.0
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (0, 120, 90), (8, 255, 255)) | cv2.inRange(hsv, (170, 120, 90), (180, 255, 255))
    return float((m > 0).mean())


def main(video, t0, t1, out_path):
    det = YOLO("yolo11m.pt")
    pose = YOLO("yolo11m-pose.pt")
    frames = []
    for t, fr in read_frames(video, float(t0), float(t1), 60.0):
        r = det.predict(fr, imgsz=1280, classes=[0, 32], conf=0.08, device=0, verbose=False, half=True)[0]
        d = [{"c": int(c), "s": round(s, 3), "b": [round(v, 1) for v in b]} for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
        p = pose.predict(fr, imgsz=1280, conf=0.3, device=0, verbose=False, half=True)[0]
        people = []
        if p.keypoints is not None:
            for b, kp in zip(p.boxes.xyxy.tolist(), p.keypoints.data.tolist()):
                people.append({"b": [round(v, 1) for v in b], "kp": [[round(a, 1), round(b_, 1), round(c, 2)] for a, b_, c in kp], "red": round(red_fraction(fr, b), 3)})
        frames.append({"t": t, "d": d, "people": people})
    json.dump({"frames": frames}, open(out_path, "w"))
    print(len(frames))


if __name__ == "__main__":
    main(*sys.argv[1:])
