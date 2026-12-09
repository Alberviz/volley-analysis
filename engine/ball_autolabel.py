import json
import os
import sys

import cv2
import numpy as np

from video_io import frames

CELL = 24
STATIC_FRAC = 0.25
GATE = 140.0
MAX_MISS = 3
MIN_LEN = 5
MIN_TRAVEL = 120.0
FILL_GAP = 3
FLIGHT_WIN = 5
FLIGHT_RMS = 4.0
FLIGHT_G = 0.5
FLIGHT_MOVE = 30.0


def feet(people):
    out = []
    for p in people:
        kp = np.asarray(p["kp"])
        reach = max(25.0, 0.12 * (p["b"][3] - p["b"][1]))
        out += [(kp[i, 0], kp[i, 1], reach) for i in (15, 16) if kp[i, 2] > 0.3]
    return out


def not_shoes(balls, people):
    fs = feet(people)
    return [b for b in balls if not any(np.hypot((b[0] + b[2]) / 2 - x, (b[1] + b[3]) / 2 - y) < r for x, y, r in fs)]


def load_scan(path):
    rows, people = {}, {}
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            rows[r["t"]] = r["balls"]
            people[r["t"]] = r["people"]
    return rows, people


def cell(x, y, H):
    if H is not None:
        q = H @ np.array([x, y, 1.0])
        x, y = q[0] / q[2], q[1] / q[2]
    return int(x // CELL), int(y // CELL)


def static_cells(window, Hs=None):
    Hs = Hs or [None] * len(window)
    counts = {}
    for balls, H in zip(window, Hs):
        for c in {cell((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, H) for b in balls}:
            counts[c] = counts.get(c, 0) + 1
    hot = {c for c, k in counts.items() if k > STATIC_FRAC * len(window)}
    return {(cx + dx, cy + dy) for cx, cy in hot for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def link(window, stat, Hs=None):
    Hs = Hs or [None] * len(window)
    active, done = [], []
    for fi, balls in enumerate(window):
        cands = []
        for b in balls:
            x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if cell(x, y, Hs[fi]) not in stat:
                cands.append((x, y, max(b[2] - b[0], b[3] - b[1]), b[4]))
        used = set()
        for tr in sorted(active, key=lambda t: -len(t)):
            last = tr[-1]
            vx = vy = 0.0
            if len(tr) > 1:
                prev = tr[-2]
                dt = max(last[0] - prev[0], 1)
                vx, vy = (last[1] - prev[1]) / dt, (last[2] - prev[2]) / dt
            gap = fi - last[0]
            px, py = last[1] + vx * gap, last[2] + vy * gap
            best, bd = None, GATE * (1 + 0.5 * (gap - 1))
            for ci, c in enumerate(cands):
                d = np.hypot(c[0] - px, c[1] - py)
                if ci not in used and d < bd:
                    best, bd = ci, d
            if best is not None:
                used.add(best)
                tr.append((fi, *cands[best]))
        for ci, c in enumerate(cands):
            if ci not in used and c[3] >= 0.15:
                active.append([(fi, *c)])
        still = []
        for tr in active:
            (done if fi - tr[-1][0] > MAX_MISS else still).append(tr)
        active = still
    done += active
    keep = []
    for tr in done:
        p = np.array(tr)
        if len(p) >= MIN_LEN and np.hypot(np.diff(p[:, 1]), np.diff(p[:, 2])).sum() >= MIN_TRAVEL:
            keep.append(p)
    return keep


def in_flight(track):
    keep = np.zeros(len(track), bool)
    for i in range(len(track) - FLIGHT_WIN + 1):
        w = track[i:i + FLIGHT_WIN]
        f = w[:, 0]
        if f[-1] - f[0] > 2 * (FLIGHT_WIN - 1):
            continue
        cy = np.polyfit(f, w[:, 2], 2)
        cx = np.polyfit(f, w[:, 1], 2)
        ry = np.sqrt(np.mean((np.polyval(cy, f) - w[:, 2]) ** 2))
        rx = np.sqrt(np.mean((np.polyval(cx, f) - w[:, 1]) ** 2))
        move = np.hypot(w[-1, 1] - w[0, 1], w[-1, 2] - w[0, 2])
        if ry < FLIGHT_RMS and rx < FLIGHT_RMS and cy[0] > FLIGHT_G / 2 and move > FLIGHT_MOVE:
            keep[i:i + FLIGHT_WIN] = True
    return track[keep]


def fill(track):
    out = {int(f): (x, y, s) for f, x, y, s, _ in track}
    fs = track[:, 0].astype(int)
    for a, b in zip(fs, fs[1:]):
        if 1 < b - a <= FILL_GAP + 1:
            near = track[(track[:, 0] >= a - 2) & (track[:, 0] <= b + 2)]
            deg = 2 if len(near) >= 4 else 1
            cx = np.polyfit(near[:, 0], near[:, 1], deg)
            cy = np.polyfit(near[:, 0], near[:, 2], deg)
            s = float(np.median(near[:, 3]))
            for f in range(a + 1, b):
                out[f] = (float(np.polyval(cx, f)), float(np.polyval(cy, f)), s)
    return out


def labels_for(window):
    stat = static_cells(window)
    lab = {i: [] for i in range(len(window))}
    for tr in link(window, stat):
        for f, (x, y, s) in fill(tr).items():
            lab[f].append((x, y, s))
    return lab, stat


def hide_static(img, stat, H):
    out = img.copy()
    soft = cv2.GaussianBlur(img, (0, 0), 8)
    Hi = np.linalg.inv(H) if H is not None else np.eye(3)
    for cx, cy in stat:
        q = Hi @ np.array([(cx + 0.5) * CELL, (cy + 0.5) * CELL, 1.0])
        x, y = int(q[0] / q[2]), int(q[1] / q[2])
        y0, x0 = max(y - CELL // 2, 0), max(x - CELL // 2, 0)
        out[y0:y0 + CELL, x0:x0 + CELL] = soft[y0:y0 + CELL, x0:x0 + CELL]
    return out


def main(video, scan_path, match_path, out_dir, val_from_point=40, step=2):
    scan, _ = load_scan(scan_path)
    ts = sorted(scan)
    pts = json.load(open(match_path))["points"]
    val_from_point, step = int(val_from_point), int(step)
    stats = {"train": [0, 0], "val": [0, 0]}
    for split in ("train", "val"):
        os.makedirs(f"{out_dir}/images/{split}", exist_ok=True)
        os.makedirs(f"{out_dir}/labels/{split}", exist_ok=True)
    for p in pts:
        split = "val" if p["id"] >= val_from_point else "train"
        times = [t for t in ts if p["t0"] <= t <= p["t1"]]
        if len(times) < 10:
            continue
        lab, stat = labels_for([scan[t] for t in times])
        keep = {round(times[i], 3): v for i, v in lab.items() if i % step == 0}
        for t, fr in frames(video, times[0], times[-1] + 1e-3, 15):
            if not keep.get(t):
                continue
            h, w = fr.shape[:2]
            name = f"p{p['id']:03d}_{t:.3f}"
            cv2.imwrite(f"{out_dir}/images/{split}/{name}.jpg", hide_static(fr, stat, None), [cv2.IMWRITE_JPEG_QUALITY, 92])
            with open(f"{out_dir}/labels/{split}/{name}.txt", "w") as fh:
                for x, y, s in keep[t]:
                    s = max(s, 10.0)
                    fh.write(f"0 {x / w:.6f} {y / h:.6f} {s / w:.6f} {s / h:.6f}\n")
            stats[split][0] += 1
            stats[split][1] += len(keep[t])
    with open(f"{out_dir}/data.yaml", "w") as fh:
        fh.write(f"path: {os.path.abspath(out_dir)}\ntrain: images/train\nval: images/val\nnames:\n  0: ball\n")
    print(stats)


if __name__ == "__main__":
    main(*sys.argv[1:])
