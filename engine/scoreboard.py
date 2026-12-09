import json
import sys
from pathlib import Path

import cv2
import numpy as np

FPS = 2.0
BOXES = {"home": (3, 40, 362, 438), "away": (44, 81, 362, 438)}
THRESH = 18.0
SETTLE = 2


def box_sig(img, box):
    y0, y1, x0, x1 = box
    return cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.int16)


def main(frames_dir, out_path):
    files = sorted(Path(frames_dir).glob("*.png"))
    stable = {}
    pending = {}
    events = []
    for i, fp in enumerate(files):
        img = cv2.imread(str(fp))
        for side, box in BOXES.items():
            sig = box_sig(img, box)
            if side not in stable:
                stable[side] = sig
                continue
            if np.abs(sig - stable[side]).mean() > THRESH:
                cand = pending.get(side)
                if cand is not None and np.abs(sig - cand[1]).mean() < 6:
                    if i - cand[0] + 1 >= SETTLE:
                        events.append({"t": round(cand[0] / FPS, 1), "side": side})
                        stable[side] = sig
                        pending.pop(side)
                else:
                    pending[side] = (i, sig)
            else:
                pending.pop(side, None)
    Path(out_path).write_text(json.dumps(events, indent=1))
    print(len(events))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
