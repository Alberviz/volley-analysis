import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from player_ground import ground_from_ref_px


def main(win_path, reg_path, cam_path, t0, t1):
    win = json.load(open(win_path))
    reg = json.load(open(reg_path))
    cam = json.load(open(cam_path))
    ts = np.array([r["t"] for r in reg])
    for fr in win["frames"]:
        if not (float(t0) <= fr["t"] <= float(t1)):
            continue
        H = np.array(reg[int(np.abs(ts - fr["t"]).argmin())]["H"])
        out = []
        for p in fr["people"]:
            kp = np.array(p["kp"])
            ank = kp[[15, 16]]
            ank = ank[ank[:, 2] > 0.3]
            if len(ank) == 0:
                continue
            q = H @ np.array([ank[:, 0].mean(), ank[:, 1].max(), 1.0])
            X, Y = ground_from_ref_px(cam, q[0] / q[2], q[1] / q[2])
            if -0.5 < X < 3.5 and -4 < Y < 1.5:
                out.append(f"X={X:.2f} Y={Y:.2f} red={p['red']:.2f} wrist_y={kp[[9,10],1].min():.0f}")
        print(round(fr["t"], 2), " | ".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
