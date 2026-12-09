import numpy as np

import ball_autolabel as A
from pose_actions import body

MAX_GAP = 4
REACH = 1.0
DIG_REACH = 0.8
PLATFORM = 0.5
OVERHEAD = 0.3
LEAVE = 1.0
LEAVE_FRAMES = 10


def flight(window, Hs):
    stat = A.static_cells(window, Hs)
    pts = {}
    for tr in A.link(window, stat, Hs):
        fl = A.in_flight(tr)
        if len(fl) >= 2:
            pts.update(A.fill(fl))
    return dict(sorted(pts.items()))


def reversals(pts):
    fs = list(pts)
    out = []
    for a, b, c in zip(fs, fs[1:], fs[2:]):
        if b - a > MAX_GAP or c - b > MAX_GAP:
            continue
        if pts[b][1] - pts[a][1] > 0 and pts[c][1] - pts[b][1] < 0:
            out.append(b)
    return out


def toucher(people, ball):
    best = None
    for k, p in enumerate(people):
        b = body(p["kp"])
        if b is None:
            continue
        kp = np.asarray(p["kp"])
        hands = kp[[9, 10]][kp[[9, 10], 2] > 0.3]
        if not len(hands):
            continue
        d = float(np.min(np.hypot(hands[:, 0] - ball[0], hands[:, 1] - ball[1]))) / b["torso"]
        if d < REACH and (best is None or d < best[1]):
            best = (k, d)
    return best


def contact_kind(p, ball, d):
    kp = np.asarray(p["kp"])
    b = body(p["kp"])
    if b is None or kp[[9, 10], 2].min() < 0.3:
        return None
    sho = kp[[5, 6], 1].mean()
    wy = kp[[9, 10], 1].mean()
    together = np.hypot(*(kp[9, :2] - kp[10, :2])) < PLATFORM * b["torso"]
    if together and wy > sho + 0.2 * b["torso"] and ball[1] > sho and d < DIG_REACH:
        return "dig"
    if together and wy < sho - OVERHEAD * b["torso"] and ball[1] < sho:
        return "set"
    return None


def leaves(pts, f, torso):
    x, y = pts[f][:2]
    return any(np.hypot(pts[g][0] - x, pts[g][1] - y) > LEAVE * torso for g in pts if f < g <= f + LEAVE_FRAMES)


def contacts(frames, window, Hs):
    pts = flight(window, Hs)
    out = []
    for f in reversals(pts):
        hit = toucher(frames[f]["people"], pts[f])
        if hit is None:
            continue
        kind = contact_kind(frames[f]["people"][hit[0]], pts[f], hit[1])
        if kind and leaves(pts, f, body(frames[f]["people"][hit[0]]["kp"])["torso"]):
            out.append({"fi": f, "k": hit[0], "t": frames[f]["t"], "kind": kind, "d": round(hit[1], 2), "ball": [round(v, 1) for v in pts[f][:2]]})
    return out
