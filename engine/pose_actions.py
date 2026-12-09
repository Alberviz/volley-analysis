import math
from bisect import bisect_left, bisect_right

import numpy as np

KP = 0.3
MIN_RUN = 2
LIFT = 0.3
GROUNDED = 0.15
COURT_X = 6.0
COURT_Y = 10.5
UPRIGHT = 0.8
SERVE_Y = 7.3
SAME_ACTION_S = 0.8
BLOCK_Y = 1.5
DOUBLE_BLOCK_S = 0.5
FACING_S = 0.35


def _ang(a, b, c):
    ux, uy, vx, vy = float(a[0] - b[0]), float(a[1] - b[1]), float(c[0] - b[0]), float(c[1] - b[1])
    cos = (ux * vx + uy * vy) / (math.hypot(ux, uy) * math.hypot(vx, vy) + 1e-9)
    return math.degrees(math.acos(min(1.0, max(-1.0, cos))))


def body(kp):
    kp = np.asarray(kp)
    ok = kp[:, 2] > KP
    if not (ok[5] and ok[6] and ok[11] and ok[12]):
        return None
    sho, hip = kp[[5, 6], :2].mean(0), kp[[11, 12], :2].mean(0)
    torso = float(np.linalg.norm(sho - hip))
    if torso < 8:
        return None
    face = [kp[i, 1] for i in range(5) if ok[i]]
    head = min(face) if face else sho[1] - 0.35 * torso
    arms = []
    for s, e, w in ((5, 7, 9), (6, 8, 10)):
        if ok[s] and ok[e] and ok[w]:
            arms.append({"up": kp[w, 1] < head - 0.25 * torso and kp[e, 1] < kp[s, 1], "ext": _ang(kp[s, :2], kp[e, :2], kp[w, :2]), "w": kp[w, :2], "e": kp[e, :2]})
        else:
            arms.append(None)
    ank = kp[[15, 16]][ok[[15, 16]]]
    return {"torso": torso, "upright": float(hip[1] - sho[1]) > UPRIGHT * torso, "arms": arms, "ank": ank[:, :2] if len(ank) else None}


def pose_of(b, lift):
    if b is None or not b["upright"]:
        return None
    L, R = b["arms"]
    up = [a for a in (L, R) if a and a["up"]]
    if L and R and len(up) == 2:
        close = np.linalg.norm(L["w"] - R["w"]) < 0.6 * b["torso"]
        if min(L["ext"], R["ext"]) > 140:
            return "both_up"
        if close and min(L["ext"], R["ext"]) > 80:
            return "hands_high"
        return None
    if len(up) == 1 and up[0]["ext"] > 120 and lift is not None and lift > LIFT:
        return "one_up_air"
    if len(up) == 1 and up[0]["ext"] > 120:
        return "one_up"
    return None


def classify(pose, X, Y, air):
    if abs(X) > COURT_X or abs(Y) > COURT_Y:
        return None
    a = abs(Y)
    if pose in ("one_up", "one_up_air") and a > SERVE_Y:
        return "serve"
    if pose == "both_up" and a < BLOCK_Y and air:
        return "block"
    if pose == "hands_high" and a < 6:
        return "set"
    if pose == "one_up_air" and a < 4.5:
        return "spike"
    return None


def detect(frames, track, ground, ref_y=None):
    bodies = {f: body(frames[f]["people"][k]["kp"]) for f, k in track}

    ank = {}
    if ref_y is not None:
        for f, _ in track:
            b = bodies[f]
            if b is not None and b["ank"] is not None:
                y = ref_y(f, float(b["ank"][:, 1].max()))
                if y is not None:
                    ank[f] = y
    fs = sorted(ank)

    def lift(f):
        if f not in ank:
            return None
        base = [ank[ff] for ff in fs[bisect_left(fs, f - 15):bisect_right(fs, f + 15)]]
        if len(base) < 5:
            return None
        return (float(np.median(base)) - ank[f]) / bodies[f]["torso"]

    lifts = {f: lift(f) for f, _ in track}
    grounded = {f for f, lf in lifts.items() if lf is not None and lf < GROUNDED}
    runs, cur = [], None
    for f, k in track:
        lf = lifts[f]
        ps = pose_of(bodies[f], lf)
        if ps and cur and f - cur[-1][0] <= 2:
            cur.append((f, k, ps, lf))
        else:
            if cur and len(cur) >= MIN_RUN:
                runs.append(cur)
            cur = [(f, k, ps, lf)] if ps else None
    if cur and len(cur) >= MIN_RUN:
        runs.append(cur)
    out = []
    for r in runs:
        poses = [p for _, _, p, _ in r]
        air = max((l for *_, l in r if l is not None), default=0) > LIFT
        rank = {"one_up_air": 4, "both_up": 3, "hands_high": 2, "one_up": 1}
        pose = max(set(poses), key=lambda p: (rank[p], poses.count(p)))
        f, k, _, _ = r[len(r) // 2]
        g = ground(f, grounded)
        if g is None:
            continue
        typ = classify(pose, g[0], g[1], air)
        if typ:
            out.append({"fi": f, "k": k, "t": frames[f]["t"], "type": typ, "n": len(r), "X": g[0], "Y": g[1]})
    kept = []
    for e in sorted(out, key=lambda e: e["t"]):
        if kept and kept[-1]["type"] == e["type"] and e["t"] - kept[-1]["t"] < SAME_ACTION_S:
            continue
        kept.append(e)
    return kept


def facing_blocks(events):
    spikes = sorted((e for e in events if e["type"] == "spike"), key=lambda e: e["t"])
    for e in spikes:
        if abs(e["Y"]) < BLOCK_Y and any(o is not e and o["type"] == "spike" and o["team"] != e["team"] and 0 <= e["t"] - o["t"] <= FACING_S for o in spikes):
            e["type"] = "block"
    return events


def double_blocks(events):
    for e in events:
        if e["type"] == "spike" and abs(e["Y"]) < BLOCK_Y and any(o["type"] == "block" and o["team"] == e["team"] and abs(o["t"] - e["t"]) <= DOUBLE_BLOCK_S for o in events):
            e["type"] = "block"
    return events
