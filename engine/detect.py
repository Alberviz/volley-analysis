import json
import sys

from ultralytics import YOLO

from video_io import frames, probe


def main(video, t0, t1, out_path, step=2, model_name="yolo11m.pt", device="cpu"):
    model = YOLO(model_name)
    fps = probe(video)["fps"]
    rows = []
    for t, frame in frames(video, t0, t1, fps / step):
        res = model.predict(frame, imgsz=1280, classes=[0, 32], conf=0.08, device=device, verbose=False)[0]
        dets = [{"c": int(c), "s": round(s, 3), "b": [round(v, 1) for v in b]} for b, c, s in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(), res.boxes.conf.tolist())]
        rows.append({"t": t, "d": dets})
    json.dump({"fps": fps, "step": step, "frames": rows}, open(out_path, "w"))
    print(len(rows))


if __name__ == "__main__":
    a = sys.argv
    main(a[1], float(a[2]), float(a[3]), a[4], int(a[5]) if len(a) > 5 else 2, a[6] if len(a) > 6 else "yolo11m.pt", a[7] if len(a) > 7 else "cpu")
