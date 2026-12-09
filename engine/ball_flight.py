import numpy as np
from scipy.optimize import least_squares

import ball_autolabel as A
from geom import apply_h

G = np.array([0.0, 0.0, 9.81])
MIN_OBS = 6
SEG_RMS = 2.5
PATH_HZ = 30
HAND_TORSO = 1.2
CONTACT_S = 0.6
SAME_FRAME_S = 0.1
SPIKE_KMH = (30, 140)
FIT_RMS = 3.0
CHASE_S = 0.8
CHASE_GAP_S = 0.15
CHASE_GATE = 120.0
CHASE_MIN_PX = 4.0
CHASE_MAX = 24
HEIGHT_RANGE = (2.2, 4.0)


def runs(pts):
    fs = sorted(pts)
    out = []
    for f in fs:
        if out and f - out[-1][-1] == 1:
            out[-1].append(f)
        else:
            out.append([f])
    return out


def quad_ok(fs, pts):
    f = np.array(fs, float)
    for d in (0, 1):
        v = np.array([pts[k][d] for k in fs])
        if np.sqrt(np.mean((np.polyval(np.polyfit(f, v, 2), f) - v) ** 2)) > SEG_RMS:
            return False
    return True


def split(fs, pts):
    out, i = [], 0
    while len(fs) - i >= MIN_OBS:
        j = i + MIN_OBS
        if not quad_ok(fs[i:j], pts):
            i += 1
            continue
        while j < len(fs) and quad_ok(fs[i:j + 1], pts):
            j += 1
        out.append(fs[i:j])
        i = j
    return out


def flights(window, Hs, times):
    stat = A.static_cells(window, Hs)
    out = []
    for tr in A.link(window, stat, Hs):
        fl = A.in_flight(tr)
        if len(fl) < 2:
            continue
        pts = A.fill(fl)
        for r in runs(pts):
            for fs in split(r, pts):
                t = np.array([times[k] for k in fs])
                xy = np.array([pts[k][:2] for k in fs])
                out.append({"t": t, "xy": xy, "H": [Hs[k] for k in fs], "cx": np.polyfit(t, xy[:, 0], 2), "cy": np.polyfit(t, xy[:, 1], 2)})
    return sorted(out, key=lambda s: s["t"][0])


def path_px(seg):
    ts = np.arange(seg["t"][0], seg["t"][-1] + 1e-6, 1 / PATH_HZ)
    xy = [int(round(float(v))) for x, y in zip(np.polyval(seg["cx"], ts), np.polyval(seg["cy"], ts)) for v in (x, y)]
    return [round(float(seg["t"][0]), 3), xy]


def hand(p):
    kp = np.asarray(p["kp"])
    ok = [j for j in (9, 10) if kp[j, 2] > 0.3]
    if not ok or kp[[5, 6, 11, 12], 2].min() < 0.3:
        return None
    j = min(ok, key=lambda j: kp[j, 1])
    torso = float(np.linalg.norm(kp[[5, 6], :2].mean(0) - kp[[11, 12], :2].mean(0)))
    return kp[j, :2], max(torso, 8.0)


def contact(seq, segs, t_ev):
    best = None
    for s in segs:
        for out, k in ((True, 0), (False, -1)):
            tc = float(s["t"][k])
            if abs(tc - t_ev) > CONTACT_S or s["H"][k] is None or not seq:
                continue
            t, _, p = min(seq, key=lambda x: abs(x[0] - tc))
            h = hand(p) if abs(t - tc) <= SAME_FRAME_S else None
            if h is None:
                continue
            d = float(np.hypot(*(s["xy"][k] - h[0]))) / h[1]
            if d < HAND_TORSO and (best is None or (out, -d) > (best["out"], -best["d"])):
                best = {"seg": s, "out": out, "k": k, "t": tc, "d": d}
    return best


def chase(dense, tc, x, y):
    ts = [t for t in dense["t"] if tc < t <= tc + CHASE_S]
    cur, vel, last, chain = np.array([x, y], float), None, tc, []
    for t in ts:
        if t - last > CHASE_GAP_S:
            break
        cands = [np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]) for b in dense["balls"][t]]
        if not cands:
            continue
        pred = cur if vel is None else cur + vel * (t - last)
        gate = CHASE_GATE if vel is None else CHASE_GATE / 2 + 0.5 * float(np.linalg.norm(vel)) * (t - last)
        d = [float(np.linalg.norm(c - pred)) for c in cands]
        c = cands[int(np.argmin(d))]
        if min(d) > gate or (vel is None and np.linalg.norm(c - cur) < CHASE_MIN_PX):
            continue
        v = (c - cur) / (t - last)
        vel = v if vel is None else 0.5 * vel + 0.5 * v
        cur, last = c, t
        chain.append((t, c[0], c[1]))
    return chain[:CHASE_MAX]


def speed(cam, reg, dense, tc, x, y, P, plane_y):
    chain = chase(dense, tc, x, y)
    if len(chain) < MIN_OBS:
        return None
    obs = [(t, apply_h(reg.at(t), u, v)) for t, u, v in chain if reg.at(t) is not None]
    if len(obs) < MIN_OBS:
        return None
    tau = np.array([t for t, _ in obs]) - tc
    ref = np.array([q for _, q in obs])

    def path(v):
        return P[None] + v[None] * tau[:, None] + 0.5 * G[None] * tau[:, None] ** 2

    best = None
    for v0 in ([0.0, -15.0, 3.0], [0.0, 15.0, 3.0], [0.0, -8.0, -3.0], [0.0, 8.0, -3.0], [5.0, 0.0, 0.0], [-5.0, 0.0, 0.0]):
        r = least_squares(lambda v: (cam.project(path(v)) - ref).ravel(), np.array(v0), loss="soft_l1", f_scale=3.0)
        if best is None or r.cost < best.cost:
            best = r
    end = path(best.x)[-1]
    kmh = float(np.linalg.norm(end - P) / tau[-1] * 3.6)
    rms = float(np.sqrt(np.mean(best.fun ** 2)))
    crosses = np.sign(best.x[1]) == -np.sign(plane_y)
    if rms <= FIT_RMS and crosses and -end[2] < -P[2] and SPIKE_KMH[0] <= kmh <= SPIKE_KMH[1]:
        return round(kmh), [[round(t, 3), int(round(u)), int(round(v))] for t, u, v in chain]
    return None


def spike_hit(cam, reg, seq, segs, t_ev, plane_y, dense):
    c = contact(seq, segs, t_ev)
    if c is None:
        return None
    s, k = c["seg"], c["k"]
    x, y = (float(v) for v in s["xy"][k])
    P = cam.on_plane_y(*apply_h(s["H"][k], x, y), plane_y)
    if not HEIGHT_RANGE[0] <= -P[2] <= HEIGHT_RANGE[1]:
        return None
    hit = {"t": round(c["t"], 3), "x": int(round(x)), "y": int(round(y)), "h": round(float(-P[2]), 2)}
    sp = speed(cam, reg, dense, c["t"], x, y, P, plane_y) if dense else None
    if sp:
        hit["kmh"], hit["out"] = sp
    return hit
