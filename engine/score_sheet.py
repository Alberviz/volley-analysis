import json
import subprocess
import sys

import cv2
import numpy as np


def grab(video, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", "crop=520:100:0:0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(100, 520, 3)


def main(video, events_path, out_path, cols=8):
    evs = json.load(open(events_path))
    tiles = []
    for e in evs:
        g = grab(video, e["t"] + 1.5)[10:95, 340:500].copy()
        cv2.putText(g, f"{e['t']:.0f}{e['side'][0].upper()}", (2, 84), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        tiles.append(g)
    while len(tiles) % int(cols):
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + int(cols)]) for i in range(0, len(tiles), int(cols))]
    cv2.imwrite(out_path, np.vstack(rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
