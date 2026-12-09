import json
import sys

import numpy as np


def main(ball_path, reg_path, t0, t1):
    trs = json.load(open(ball_path))
    reg = json.load(open(reg_path))
    ts = np.array([r["t"] for r in reg])
    for k, tr in enumerate(trs):
        pts = [p for p in tr["pts"] if float(t0) <= p["t"] <= float(t1)]
        if len(pts) < 5:
            continue
        rows = []
        for p in pts:
            H = np.array(reg[int(np.abs(ts - p["t"]).argmin())]["H"])
            v = H @ np.array([p["x"], p["y"], 1.0])
            rows.append(f"{p['t']:.2f}:({v[0]/v[2]:.0f},{v[1]/v[2]:.0f})")
        print(k, " ".join(rows[::2]))


if __name__ == "__main__":
    main(*sys.argv[1:])
