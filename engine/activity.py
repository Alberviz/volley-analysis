import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from geom import Camera, Registration, apply_h


def ground_points(fr, H, cam):
    pts = []
    for p in fr["people"]:
        kp = np.array(p["kp"])
        ank = kp[[15, 16]]
        ank = ank[ank[:, 2] > 0.3]
        if not len(ank):
            continue
        X, Y = cam.ground(*apply_h(H, ank[:, 0].mean(), ank[:, 1].max()))
        if -2 < X < 11 and -12 < Y < 12:
            pts.append((X, Y))
    return np.array(pts).reshape(-1, 2)


def main(scan_path, regs_path, cam_path, out_path, top=6):
    cam = Camera(cam_path)
    reg = Registration(regs_path)
    prev, rows = None, []
    with open(scan_path) as fh:
        for line in fh:
            fr = json.loads(line)
            H = reg.at(fr["t"])
            if H is None:
                prev = None
                continue
            g = ground_points(fr, H, cam)
            if prev is not None and len(g) and len(prev[1]):
                dt = fr["t"] - prev[0]
                d = np.sqrt(((g[:, None, :] - prev[1][None, :, :]) ** 2).sum(-1)).min(1)
                sp = np.sort(np.minimum(d / dt, 8.0))[::-1][: int(top)]
                rows.append([round(fr["t"], 3), round(float(sp.mean()), 3), len(g)])
            prev = (fr["t"], g)
    json.dump(rows, open(out_path, "w"))
    print(len(rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
