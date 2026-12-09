import bisect
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from geom import Camera, Registration, apply_h

CELL = 16
STATIC_WIN = 3.0
STATIC_FRAC = 0.45
MAX_MISS = 12
MIN_LEN = 8
MIN_TRAVEL = 50
MIN_CONF = 0.2
MIN_SPEED = 150
MERGE_GAP = 3.0
MIN_RALLY = 2.5
LAMBDA = 300.0
CAP = 400.0
MAX_SEG = 90
GAP_BREAK = 0.3
KP_TOUCH = [0, 5, 6, 7, 8, 9, 10, 13, 14]
COLS = 7


def load_scan(path, t0, t1):
    out = []
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            if r["t"] < t0:
                continue
            if r["t"] > t1:
                break
            out.append(r)
    return out


def ball_candidates(frames, reg):
    cands = []
    for fi, fr in enumerate(frames):
        H = reg.at(fr["t"])
        fr["H"] = H
        if H is None:
            continue
        for x0, y0, x1, y1, s in fr["balls"]:
            r = (x1 - x0 + y1 - y0) / 4
            asp = (x1 - x0) / max(y1 - y0, 1e-3)
            if s < 0.1 or r < 3 or r > 30 or not 0.75 < asp < 1.33:
                continue
            u, v = apply_h(H, (x0 + x1) / 2, (y0 + y1) / 2)
            cands.append([fi, fr["t"], u, v, r, s])
    return cands


def mark_static(cands, frames):
    grid = {}
    for k, c in enumerate(cands):
        grid.setdefault((int(c[2] // CELL), int(c[3] // CELL)), []).append((c[1], c[0]))
    for v in grid.values():
        v.sort()
    ft = [f["t"] for f in frames]
    out = []
    for c in cands:
        cx, cy = int(c[2] // CELL), int(c[3] // CELL)
        seen = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                lst = grid.get((cx + dx, cy + dy))
                if not lst:
                    continue
                a = bisect.bisect_left(lst, (c[1] - STATIC_WIN, -1))
                b = bisect.bisect_right(lst, (c[1] + STATIC_WIN, 1 << 30))
                seen.update(fi for _, fi in lst[a:b])
        n = bisect.bisect_right(ft, c[1] + STATIC_WIN) - bisect.bisect_left(ft, c[1] - STATIC_WIN)
        out.append(len(seen) >= STATIC_FRAC * n)
    return out


def link(cands, static):
    by_frame = {}
    for c, st in zip(cands, static):
        if not st:
            by_frame.setdefault(c[0], []).append(c)
    active, done = [], []
    for fi in sorted(by_frame):
        cs = by_frame[fi]
        used = set()
        pairs = []
        for ti, tr in enumerate(active):
            last = tr["pts"][-1]
            dt = cs[0][1] - last[1]
            px, py = last[2] + tr["v"][0] * dt, last[3] + tr["v"][1] * dt
            gate = 120 if len(tr["pts"]) == 1 else 40 + 0.5 * np.hypot(*tr["v"]) * dt
            for ci, c in enumerate(cs):
                d = np.hypot(c[2] - px, c[3] - py)
                if d < gate:
                    pairs.append((d, ti, ci))
        pairs.sort()
        took = set()
        for d, ti, ci in pairs:
            if ti in took or ci in used:
                continue
            tr = active[ti]
            last = tr["pts"][-1]
            c = cs[ci]
            dt = max(c[1] - last[1], 1e-3)
            tr["v"] = ((c[2] - last[2]) / dt, (c[3] - last[3]) / dt)
            tr["pts"].append(c)
            tr["miss"] = 0
            took.add(ti)
            used.add(ci)
        for ti, tr in enumerate(active):
            if ti not in took:
                tr["miss"] += 1
        for ci, c in enumerate(cs):
            if ci not in used:
                active.append({"pts": [c], "v": (0.0, 0.0), "miss": 0})
        keep = []
        for tr in active:
            (done if tr["miss"] > MAX_MISS else keep).append(tr)
        active = keep
    done += active
    out = []
    for tr in done:
        p = np.array([c[1:4] for c in tr["pts"]])
        conf = np.mean([c[5] for c in tr["pts"]])
        if len(p) < MIN_LEN or np.hypot(*(p[:, 1:].max(0) - p[:, 1:].min(0))) < MIN_TRAVEL or conf < MIN_CONF:
            continue
        sp = np.hypot(*np.diff(p[:, 1:], axis=0).T) / np.maximum(np.diff(p[:, 0]), 1e-3)
        if np.median(sp) >= MIN_SPEED:
            out.append(p)
    return out


def segment_rallies(tracks):
    iv = sorted((p[0, 0], p[-1, 0]) for p in tracks)
    merged = []
    for a, b in iv:
        if merged and a - merged[-1][1] < MERGE_GAP:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [m for m in merged if m[1] - m[0] >= MIN_RALLY]


def rally_path(tracks, t0, t1):
    sel = sorted((p for p in tracks if p[-1, 0] >= t0 and p[0, 0] <= t1), key=len, reverse=True)
    taken = []
    pts = []
    for p in sel:
        q = p[(p[:, 0] >= t0) & (p[:, 0] <= t1)]
        q = q[[all(not (a - 0.02 <= t <= b + 0.02) for a, b in taken) for t in q[:, 0]]]
        if len(q):
            taken.append((q[0, 0], q[-1, 0]))
            pts.append(q)
    if not pts:
        return np.zeros((0, 3))
    allp = np.vstack(pts)
    return allp[np.argsort(allp[:, 0])]


def fit_cost(seg):
    if len(seg) <= 3:
        return 0.0, None
    t = seg[:, 0] - seg[0, 0]
    A = np.column_stack([np.ones_like(t), t, t * t])
    coef, *_ = np.linalg.lstsq(A, seg[:, 1:3], rcond=None)
    r = ((A @ coef - seg[:, 1:3]) ** 2).sum(1)
    return float(np.minimum(r, CAP).sum()), coef


def piecewise(path):
    n = len(path)
    best = np.full(n + 1, np.inf)
    best[0] = 0.0
    prev = np.zeros(n + 1, int)
    for j in range(1, n + 1):
        for i in range(max(0, j - MAX_SEG), j):
            if i < j - 1 and (np.diff(path[i:j, 0]) > GAP_BREAK).any():
                continue
            c = best[i] + fit_cost(path[i:j])[0] + LAMBDA
            if c < best[j]:
                best[j], prev[j] = c, i
    segs, j = [], n
    while j > 0:
        segs.append((prev[j], j))
        j = prev[j]
    return segs[::-1]


def poly_eval(seg, t):
    if len(seg) < 3:
        k = 0 if abs(t - seg[0, 0]) < abs(t - seg[-1, 0]) else -1
        if len(seg) == 1:
            return seg[k, 1:3]
        v = (seg[-1, 1:3] - seg[0, 1:3]) / max(seg[-1, 0] - seg[0, 0], 1e-3)
        return seg[k, 1:3] + v * (t - seg[k, 0])
    deg = 2 if len(seg) >= 4 else 1
    tt = seg[:, 0] - seg[0, 0]
    cu = np.polyfit(tt, seg[:, 1], deg)
    cv = np.polyfit(tt, seg[:, 2], deg)
    return np.array([np.polyval(cu, t - seg[0, 0]), np.polyval(cv, t - seg[0, 0])])


def touch_between(a, b):
    ts = np.linspace(a[-1, 0] - 0.05, b[0, 0] + 0.05, 25)
    d = [np.linalg.norm(poly_eval(a, t) - poly_eval(b, t)) for t in ts]
    k = int(np.argmin(d))
    t = float(ts[k])
    return t, (poly_eval(a, t) + poly_eval(b, t)) / 2, float(d[k])


def person_ground(cam, H, p):
    kp = np.array(p["kp"])
    ank = kp[[15, 16]]
    ank = ank[ank[:, 2] > 0.3]
    if len(ank):
        x, y = ank[:, 0].mean(), ank[:, 1].max()
    else:
        x, y = (p["b"][0] + p["b"][2]) / 2, p["b"][3]
    return cam.ground(*apply_h(H, x, y))


def identity(p, players):
    best, bd = None, 1e9
    for pid, pl in players.items():
        f = pl["firma"]
        d = np.abs(np.array(p["torso"]) - f["torso"]).sum() + 0.7 * np.abs(np.array(p["shorts"]) - f["shorts"]).sum()
        if d < bd:
            best, bd = pid, d
    return (best, round(float(bd), 2)) if bd < 0.9 else (None, round(float(bd), 2))


def attribute(frames, ftimes, cam, t, uv_ref, players):
    k = bisect.bisect_left(ftimes, t)
    best = None
    for fi in (k - 1, k, k + 1):
        if not (0 <= fi < len(frames)) or frames[fi]["H"] is None:
            continue
        fr = frames[fi]
        x, y = apply_h(np.linalg.inv(fr["H"]), *uv_ref)
        for p in fr["people"]:
            kp = np.array(p["kp"])
            pts = kp[KP_TOUCH]
            pts = pts[pts[:, 2] > 0.3]
            if not len(pts):
                continue
            h = p["b"][3] - p["b"][1]
            d = float(np.hypot(pts[:, 0] - x, pts[:, 1] - y).min())
            sc = d / max(h, 1)
            if d < 0.45 * h + 15 and (best is None or sc < best[0]):
                best = (sc, fi, p, x, y)
    if best is None:
        return None
    sc, fi, p, x, y = best
    X, Y = person_ground(cam, frames[fi]["H"], p)
    ident, dist = identity(p, players)
    return {"score": round(sc, 2), "box": p["b"], "X": round(X, 2), "Y": round(Y, 2), "ident": ident, "id_dist": dist, "img": [round(x, 1), round(y, 1)]}


def rally_windows(score, whistles):
    wt = sorted(w["t"] for w in whistles)
    out = []
    for e in score:
        ends = [w for w in wt if e["t"] - 12 <= w <= e["t"] + 1.5]
        end = ends[-1] if ends else e["t"]
        starts = [w for w in wt if end - 40 <= w <= end - 2.5]
        start = starts[-1] if starts else end - 15
        if out and abs(out[-1]["t1"] - end) < 1.0:
            out[-1]["events"].append(e)
            continue
        out.append({"t0": start, "t1": end + 0.5, "events": [e]})
    return out


def load_ballscan(path):
    out = []
    with open(path) as fh:
        for line in fh:
            out.append(json.loads(line))
    return out


def main(scan_path, ballscan_path, regs_path, cam_path, players_path, out_path):
    cam = Camera(cam_path)
    reg = Registration(regs_path)
    players = json.load(open(players_path))
    rallies = []
    for w in load_ballscan(ballscan_path):
        a, b = w["t0"], w["t1"]
        frames = load_scan(scan_path, a - 1, b + 1)
        for fr in frames:
            fr["H"] = reg.at(fr["t"])
        ftimes = [f["t"] for f in frames]
        bframes = [{"t": t, "balls": balls} for t, balls in w["frames"]]
        cands = ball_candidates(bframes, reg)
        static = mark_static(cands, bframes)
        tracks = link(cands, static)
        path = rally_path(tracks, a, b)
        rally = {"w": w["w"], "t0": a, "t1": b, "n_ball": len(path), "segments": [], "path": [], "touches": []}
        if len(path) >= 6:
            pieces = [path[i:j] for i, j in piecewise(path)]
            for A, B in zip(pieces, pieces[1:]):
                t, uv, gap = touch_between(A, B)
                who = attribute(frames, ftimes, cam, t, uv, players)
                rally["touches"].append({"t": round(t, 3), "uv": [round(float(uv[0]), 1), round(float(uv[1]), 1)], "fit_gap": round(gap, 1), "who": who})
            rally["segments"] = [[round(p[0, 0], 3), round(p[-1, 0], 3), len(p)] for p in pieces]
            rally["path"] = [[round(float(x), 3), round(float(y), 1), round(float(z), 1)] for x, y, z in path]
        rallies.append(rally)
        print(f"{a:.1f}-{b:.1f} ball={len(path)} tracks={len(tracks)} touches={len(rally['touches'])}")
    json.dump({"rallies": rallies}, open(out_path, "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
