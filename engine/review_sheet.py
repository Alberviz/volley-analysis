import json
import sys

import cv2
import numpy as np

from video_io import frame_at

TW, TH = 384, 216


def grab(video, t):
    return frame_at(video, t).copy()


def tile(fr, cx, cy, label, zoom=2.5, box=None):
    if box:
        h = int(min(1080, max(160, 1.8 * (box[3] - box[1]))))
        w = int(h * 16 / 9)
        zoom = 1080 / h
    else:
        w, h = int(1920 / zoom), int(1080 / zoom)
    x0 = int(min(max(cx - w / 2, 0), 1920 - w))
    y0 = int(min(max(cy - h / 2, 0), 1080 - h))
    crop = cv2.resize(fr[y0:y0 + h, x0:x0 + w], (TW, TH))
    sx, sy = TW / w, TH / h
    if box:
        cv2.rectangle(crop, (int((box[0] - x0) * sx), int((box[1] - y0) * sy)), (int((box[2] - x0) * sx), int((box[3] - y0) * sy)), (0, 255, 255), 2)
    else:
        cv2.circle(crop, (int((cx - x0) * sx), int((cy - y0) * sy)), 14, (0, 255, 255), 2)
    cv2.rectangle(crop, (0, 0), (TW, 22), (0, 0, 0), -1)
    cv2.putText(crop, label, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1)
    return crop


def main(video, items_path, out_path, cols=4):
    items = json.load(open(items_path))
    tiles = [tile(grab(video, it["t"]), it["x"], it["y"], it["label"], box=it.get("box")) for it in items]
    cols = int(cols)
    while len(tiles) % cols:
        tiles.append(np.zeros((TH, TW, 3), np.uint8))
    cv2.imwrite(out_path, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == "__main__":
    main(*sys.argv[1:])
