import json
import subprocess
import sys

import cv2
import numpy as np

W, H = 520, 100
THRESH = 18.0
SETTLE = 2


def scan_segment(video, t0, t1, boxes, fps, events):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0), "-to", str(t1), "-i", video, "-vf", f"fps={fps},crop={W}:{H}:0:0", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    stable, pending, i = {}, {}, 0
    while True:
        raw = p.stdout.read(W * H)
        if len(raw) < W * H:
            break
        g = np.frombuffer(raw, np.uint8).reshape(H, W).astype(np.int16)
        i += 1
        for side, (y0, y1, x0, x1) in boxes.items():
            sig = g[y0:y1, x0:x1]
            if side not in stable:
                stable[side] = sig
                continue
            if np.abs(sig - stable[side]).mean() > THRESH:
                cand = pending.get(side)
                if cand is not None and np.abs(sig - cand[1]).mean() < 6:
                    if i - cand[0] + 1 >= SETTLE:
                        events.append({"t": round(t0 + (cand[0] - 1) / fps, 1), "side": side})
                        stable[side] = sig
                        pending.pop(side)
                else:
                    pending[side] = (i, sig)
            else:
                pending.pop(side, None)


def main(video, segments_json, out_path, fps=2.0):
    events = []
    for seg in json.load(open(segments_json)):
        evs = []
        scan_segment(video, seg["t0"], seg["t1"], {k: tuple(v) for k, v in seg["boxes"].items()}, float(fps), evs)
        for e in evs:
            e["set"] = seg["set"]
        events += evs
    json.dump(events, open(out_path, "w"), indent=1)
    for s in sorted({e["set"] for e in events}):
        print("set", s, {side: sum(e["set"] == s and e["side"] == side for e in events) for side in ("home", "away")})


if __name__ == "__main__":
    main(*sys.argv[1:])
