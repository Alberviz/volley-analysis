import json
import sys
from collections import defaultdict

import numpy as np

BALL = 32
CELL = 24
STATIC_FRAC = 0.2
GATE = 90.0
MAX_MISS = 6
MIN_LEN = 8
MIN_TRAVEL = 80.0


def centers(frame):
    out = []
    for d in frame["d"]:
        if d["c"] != BALL:
            continue
        x0, y0, x1, y1 = d["b"]
        out.append((0.5 * (x0 + x1), 0.5 * (y0 + y1), max(x1 - x0, y1 - y0), d["s"]))
    return out


def static_cells(frames):
    counts = defaultdict(int)
    for f in frames:
        seen = {(int(x // CELL), int(y // CELL)) for x, y, _, _ in centers(f)}
        for c in seen:
            counts[c] += 1
    n = len(frames)
    hot = {c for c, k in counts.items() if k > STATIC_FRAC * n}
    return {(cx + dx, cy + dy) for cx, cy in hot for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def track(frames):
    stat = static_cells(frames)
    active, done = [], []
    for fi, f in enumerate(frames):
        cands = [c for c in centers(f) if (int(c[0] // CELL), int(c[1] // CELL)) not in stat]
        used = set()
        for tr in sorted(active, key=lambda t: -len(t["p"])):
            last = tr["p"][-1]
            if len(tr["p"]) > 1:
                prev = tr["p"][-2]
                dt = max(last[0] - prev[0], 1)
                vx, vy = (last[1] - prev[1]) / dt, (last[2] - prev[2]) / dt
            else:
                vx = vy = 0.0
            gap = fi - last[0]
            px, py = last[1] + vx * gap, last[2] + vy * gap
            best, bd = None, GATE * (1 + 0.5 * (gap - 1))
            for ci, c in enumerate(cands):
                if ci in used:
                    continue
                d = np.hypot(c[0] - px, c[1] - py)
                if d < bd:
                    best, bd = ci, d
            if best is not None:
                used.add(best)
                c = cands[best]
                tr["p"].append((fi, c[0], c[1], c[2], c[3]))
        for ci, c in enumerate(cands):
            if ci not in used and c[3] >= 0.15:
                active.append({"p": [(fi, c[0], c[1], c[2], c[3])]})
        still = []
        for tr in active:
            (done if fi - tr["p"][-1][0] > MAX_MISS else still).append(tr)
        active = still
    done += active
    keep = []
    for tr in done:
        p = np.array(tr["p"])
        if len(p) < MIN_LEN:
            continue
        travel = np.hypot(np.diff(p[:, 1]), np.diff(p[:, 2])).sum()
        if travel < MIN_TRAVEL:
            continue
        keep.append(tr)
    return keep


def main(det_path, out_path):
    det = json.load(open(det_path))
    frames = det["frames"]
    trs = track(frames)
    out = []
    for tr in trs:
        out.append({"pts": [{"t": frames[fi]["t"], "x": round(x, 1), "y": round(y, 1), "r": round(s / 2, 1), "s": c} for fi, x, y, s, c in tr["p"]]})
    out.sort(key=lambda t: t["pts"][0]["t"])
    json.dump(out, open(out_path, "w"))
    for t in out:
        a, b = t["pts"][0], t["pts"][-1]
        print(f"{a['t']:.2f}-{b['t']:.2f} n={len(t['pts'])} ({a['x']:.0f},{a['y']:.0f})->({b['x']:.0f},{b['y']:.0f}) ymin={min(p['y'] for p in t['pts']):.0f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
