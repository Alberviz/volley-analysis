import json
import sys
from pathlib import Path

import cv2
from ultralytics import YOLO

from scan import appearance
from video_io import frame_at, probe

N = 12
EDGE = 0.08


def times(project, video, n):
    match = project / "match.json"
    if match.exists():
        pts = json.loads(match.read_text())["points"]
        if len(pts) >= n:
            pick = [pts[round(i * (len(pts) - 1) / (n - 1))] for i in range(n)]
            return [round((p["t0"] + p["t_score"]) / 2, 2) for p in pick]
    d = probe(str(project / video))["duration"]
    return [round(d * (EDGE + (1 - 2 * EDGE) * i / (n - 1)), 2) for i in range(n)]


def main(project_dir, video, n=N):
    project = Path(project_dir).resolve()
    out = project / "setup"
    out.mkdir(exist_ok=True)
    pose = YOLO("yolo11m-pose.pt")
    frames = []
    for i, t in enumerate(times(project, video, int(n))):
        fr = frame_at(str(project / video), t)
        name = f"f{i:02d}.jpg"
        cv2.imwrite(str(out / name), fr, [cv2.IMWRITE_JPEG_QUALITY, 85])
        people = []
        r = pose.predict(fr, imgsz=1280, conf=0.4, verbose=False)[0]
        if r.keypoints is not None:
            for b, kp in zip(r.boxes.xyxy.tolist(), r.keypoints.data.cpu().numpy()):
                torso, shorts = appearance(fr, kp)
                if sum(torso):
                    people.append({"b": [round(v, 1) for v in b], "torso": torso, "shorts": shorts})
        frames.append({"t": t, "img": name, "w": fr.shape[1], "h": fr.shape[0], "people": people})
    (out / "frames.json").write_text(json.dumps({"video": video, "frames": frames}))
    print(len(frames), "fotogramas,", sum(len(f["people"]) for f in frames), "personas")


if __name__ == "__main__":
    main(*sys.argv[1:])
