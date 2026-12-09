import json
import sys

from ultralytics import YOLO

from video_io import frames

FPS = 60
BEFORE = 0.1
AFTER = 0.8
BATCH = 16


def main(video, match_path, weights, out_path, conf=0.15, imgsz=1280):
    model = YOLO(weights)
    wins = sorted({(round(e["hit"]["t"] - BEFORE, 3), round(e["hit"]["t"] + AFTER, 3)) for p in json.load(open(match_path))["points"] for e in p["events"] if e.get("hit")})
    with open(out_path, "w") as fh:
        for a, b in wins:
            buf = []
            for t, fr in frames(video, a, b, FPS):
                buf.append((t, fr))
            for i in range(0, len(buf), BATCH):
                chunk = buf[i:i + BATCH]
                for (t, _), r in zip(chunk, model.predict([f for _, f in chunk], imgsz=int(imgsz), conf=float(conf), device=0, verbose=False, half=True)):
                    fh.write(json.dumps({"t": t, "balls": [[round(v, 1) for v in bx] + [round(s, 2)] for bx, s in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]}) + "\n")
    print(len(wins), "ventanas")


if __name__ == "__main__":
    main(*sys.argv[1:])
